from typing import (Annotated,
                    Optional)

from fastapi import Body
from pydantic import BaseModel


class AuthRegisterBaseSchema(BaseModel):
    phone_number: Annotated[str, Body(Ellipsis, pattern=r'^?09\d{9}$')]


class AuthLoginInSchema(AuthRegisterBaseSchema):
    password: Annotated[str, Body(Ellipsis, pattern=r'\d.*[A-Z]|[A-Z].*\d', min_length=6)]


class AuthRegisterInSchema(AuthRegisterBaseSchema):
    username: Annotated[Optional[str], Body(None, max_length=50)]
    password: Annotated[str, Body(Ellipsis, pattern=r'\d.*[A-Z]|[A-Z].*\d', min_length=6)]
