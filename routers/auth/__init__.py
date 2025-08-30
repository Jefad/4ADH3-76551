from fastapi import APIRouter

auth_router = APIRouter(prefix="/auth")

from .auth_views import (login_by_password,
                         login_by_refresh,
                         register)
