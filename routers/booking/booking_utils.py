from typing import Optional

from fastapi import (HTTPException,
                     status)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import (Reservation,
                       Seat,
                       Table)
from main.config import SEAT_PRICE


async def seed_data(session: AsyncSession) -> None:
    """Seeds the database with initial tables and seats"""
    async with session.begin():
        try:
            fetch_data = await session.execute(select(Table))
            if fetch_data.scalar_one() > 0:
                return
        except Exception as e:
            print(f"Warning {str(e)}")
            pass

        # Create 10 tables
        capacities = [4, 4, 5, 5, 6, 7, 8, 8, 9, 10]

        for i in range(len(capacities)):
            table = Table(table_number=i+1, capacity=capacities[i])
            session.add(table)
            await session.flush()
            for _ in range(capacities[i]):
                seat = Seat(table_id=table.id)
                session.add(seat)


async def create_booking(user_id: int,
                         num_individuals: int,
                         session: AsyncSession) -> Optional[Reservation]:
    """Creates a booking for a given number of individuals"""
    async with session.begin():
        required_seats = num_individuals
        if num_individuals % 2 != 0:
            # Fetch ordered tables and find smallest
            fetch_tables = await session.execute(
                select(Table).where(Table.capacity.__ge__(num_individuals)).order_by(Table.capacity))
            first_table = fetch_tables.scalars().first()

            # Compare the table capacity and the num_individuals in terms of whether it is an odd number
            if first_table and num_individuals == first_table.capacity:
                required_seats = num_individuals
            else:
                required_seats = num_individuals + 1

        # Find the best table
        fetch_tables = await session.execute(select(Table).order_by(Table.capacity))
        all_tables = fetch_tables.scalars().all()

        best_table = None

        for table in all_tables:
            # Check available seats
            fetch_seats = await session.execute(
                select(Seat).where(Seat.table_id.__eq__(table.id), Seat.is_booked.__eq__(False)))
            all_seats = len(fetch_seats.scalars().all())

            if all_seats >= required_seats:
                best_table = table
                break

        if not best_table:
            return None

        # Calculate booking cost
        if required_seats == best_table.capacity:
            cost = (best_table.capacity - 1) * SEAT_PRICE
        else:
            cost = required_seats * SEAT_PRICE

        # Book the seats
        fetch_seats = await session.execute(
            select(Seat).where(Seat.table_id.__eq__(best_table.id), Seat.is_booked.__eq__(False)).limit(
                required_seats))
        all_seats = fetch_seats.scalars().all()

        for seat in all_seats:
            seat.is_booked = True

        # Create reservation record in the db
        reservation = Reservation(user_id=user_id, table_id=best_table.id, num_seats=required_seats, cost=cost)
        session.add(reservation)

        await session.flush()

        result = await session.execute(select(Reservation)
                                       .where(Reservation.id == reservation.id)
                                       .options(selectinload(Reservation.table),
                                                selectinload(Reservation.user)))

        return result.scalars().one()


async def cancel_booking(user_id: int,
                         reservation_id: int,
                         session: AsyncSession) -> bool:
    """Cancels a booking by reservation ID"""
    async with session.begin():
        fetch_reserves = await session.execute(select(Reservation).where(Reservation.id.__eq__(reservation_id)))
        first_reserve = fetch_reserves.scalars().one_or_none()

        if not first_reserve:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail="Reservation not found")
        if first_reserve.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Not permitted to cancel this reservation")
        if first_reserve.is_canceled:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail="Reservation already canceled")

        first_reserve.is_canceled = True

        # Free up the seats
        fetch_seats = await session.execute(select(Seat).where(
                Seat.table_id.__eq__(first_reserve.table_id), Seat.is_booked.__eq__(True)).limit(
                first_reserve.num_seats))
        all_seats = fetch_seats.scalars().all()

        for seat in all_seats:
            seat.is_booked = False

        await session.delete(first_reserve)

    return True
