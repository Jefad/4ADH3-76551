from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .settings import Settings

app = FastAPI(title="Restaurant Booking API",
              description="API for booking tables in a restaurant.",
              version="1.0.0")

setting = Settings()

from .config import allow_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from . import startup

from routers.auth import auth_router
from routers.booking import booking_router

app.include_router(auth_router, tags=['auth'])
app.include_router(booking_router, tags=['reservation'])
