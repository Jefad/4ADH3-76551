from pydantic import (BaseModel,
                      ConfigDict,
                      Field)


class BookingBaseSchema(BaseModel):
    id: int = Field(title="Reservation ID", alias="reservation_id")


class BookingOutSchema(BookingBaseSchema):
    table_number: int = Field(title="Table Identifier", alias="table_id")
    num_seats: int = Field(title="Number of Seats Booked", alias="seats")
    cost: float = Field(title="Table Reservation Cost")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
