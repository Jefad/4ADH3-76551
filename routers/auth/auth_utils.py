from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User


async def get_user(phone_num: str,
                   session: AsyncSession) -> User:

    fetch_user = await session.execute(select(User).where(User.phone_number.__eq__(phone_num)))
    user = fetch_user.scalars().one_or_none()

    return user
