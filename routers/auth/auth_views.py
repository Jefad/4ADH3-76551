from fastapi import (Depends,
                     HTTPException,
                     Response,
                     Security,
                     status)
from fastapi_jwt import JwtAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_async_db
from db.models import User
from security.jwt_operations import (access_security,
                                     refresh_security)
from security.password_operations import (get_password_hash,
                                          verify_password)
from . import auth_router
from .auth_schemas import (AuthLoginInSchema,
                           AuthRegisterInSchema)
from .auth_utils import get_user


@auth_router.post('/register')
async def register(body: AuthRegisterInSchema,
                   session: AsyncSession = Depends(get_async_db)):
    user = await get_user(body.phone_number, session)

    if user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="This phone number already exist.")

    user = User(username=body.username,
                phone_number=body.phone_number,
                hashed_password=get_password_hash(body.password))
    session.add(user)

    try:
        await session.commit()
    except:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected database error occurred.")

    return {"message": "Registration was successful."}


@auth_router.post("/login")
async def login_by_password(body: AuthLoginInSchema,
                            response: Response,
                            session: AsyncSession = Depends(get_async_db)):
    user = await get_user(body.phone_number, session)

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="This phone number has not been registered before.")
    if not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Wrong password")

    access_token = access_security.create_access_token(subject={"id": f"{user.id}"})
    refresh_token = refresh_security.create_refresh_token(subject={"id": f"{user.id}"})

    # access_security.set_access_cookie(response, access_token)
    # refresh_security.set_refresh_cookie(response, refresh_token)

    return {"access_token": access_token, "refresh_token": refresh_token}


@auth_router.post("/login_by_refresh")
def login_by_refresh(response: Response,
                     credentials: JwtAuthorizationCredentials = Security(refresh_security)):
    access_token = access_security.create_access_token(subject=credentials.subject)

    # access_security.set_access_cookie(response, access_token)
    # refresh_security.set_refresh_cookie(response, refresh_token)

    return {"access_token": access_token}
