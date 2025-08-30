from typing import Annotated

from fastapi import (Depends,
                     HTTPException,
                     Security,
                     status)
from fastapi_jwt import JwtAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_async_db
from security.jwt_operations import access_security
from . import booking_router
from .booking_schemas import BookingOutSchema
from .booking_utils import (cancel_booking,
                            create_booking)


@booking_router.post("/book",
                     response_model=BookingOutSchema,
                     status_code=status.HTTP_201_CREATED)
async def create_reservation(session: Annotated[AsyncSession, Depends(get_async_db)],
                             credentials: Annotated[JwtAuthorizationCredentials, Security(access_security)],
                             num_individuals: int):
    """
    Creates a new reservation
    - `num_individuals`: The number of people for the reservation.
    """
    reservation = await create_booking(int(credentials.subject['id']), num_individuals, session)
    if not reservation:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Could not find a suitable table for the given number of individuals.")
    result_dict = {
        "id": reservation.id,
        "table_number": reservation.table.table_number,
        "num_seats": reservation.num_seats,
        "cost": reservation.cost
    }
    result = BookingOutSchema.model_validate(result_dict)

    return result


@booking_router.post('/cancel',
                     status_code=status.HTTP_202_ACCEPTED)
async def cancel_reservation(session: Annotated[AsyncSession, Depends(get_async_db)],
                             credentials: Annotated[JwtAuthorizationCredentials, Security(access_security)],
                             reservation_id: int):
    """
    Cancels an existing reservation
    - `reservation_id`: The ID of the reservation to cancel.
    """
    success = await cancel_booking(int(credentials.subject['id']), reservation_id, session)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Reservation not found.")

    return {"message": "Reservation cancelled successfully."}
