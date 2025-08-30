from fastapi import APIRouter

booking_router = APIRouter(prefix='')

from .booking_views import (cancel_reservation,
                            create_reservation)
