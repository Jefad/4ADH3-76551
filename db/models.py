from datetime import datetime

from sqlalchemy import (ForeignKey,
                        func)
from sqlalchemy.orm import (Mapped,
                            mapped_column,
                            relationship)

from db.base import Base


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    username: Mapped[str] = mapped_column(nullable=True, index=True)
    phone_number: Mapped[str] = mapped_column(unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    reservations: Mapped[list["Reservation"]] = relationship("Reservation", back_populates="user")


class Seat(Base):
    __tablename__ = "seats"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    table_id: Mapped[int] = mapped_column(ForeignKey("tables.id", onupdate="CASCADE", ondelete="CASCADE"))
    is_booked: Mapped[bool] = mapped_column(default=False)

    table: Mapped["Table"] = relationship("Table", back_populates="seats")


class Table(Base):
    __tablename__ = 'tables'

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    table_number : Mapped[int] = mapped_column(unique=True, nullable=False)
    capacity: Mapped[int] = mapped_column(nullable=False)

    seats: Mapped[list["Seat"]] = relationship("Seat", back_populates="table")
    reservations: Mapped[list["Reservation"]] = relationship("Reservation", back_populates="table")


class Reservation(Base):
    __tablename__ = 'reservations'

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", onupdate="CASCADE", ondelete="CASCADE"))
    table_id: Mapped[int] = mapped_column(ForeignKey("tables.id", onupdate="CASCADE", ondelete="CASCADE"))
    num_seats: Mapped[int] = mapped_column(nullable=False)
    cost: Mapped[float] = mapped_column(nullable=False)
    is_canceled: Mapped[bool] = mapped_column(default=False)
    booked_at: Mapped[datetime] = mapped_column(server_default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="reservations")
    table: Mapped["Table"] = relationship("Table", back_populates="reservations")
