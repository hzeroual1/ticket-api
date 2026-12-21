"""Request and response models."""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_validator,
)


def utcnow() -> datetime:
    return datetime.now(UTC)


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    venue: str = Field(min_length=1, max_length=120)
    starts_at: AwareDatetime
    capacity: int = Field(ge=1, le=100_000, strict=True)
    price_cents: int = Field(ge=0, le=1_000_000, strict=True)

    @field_validator("starts_at")
    @classmethod
    def starts_in_future(cls, value: datetime) -> datetime:
        if value <= utcnow():
            raise ValueError("starts_at must be in the future")
        return value


class Event(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    venue: str
    starts_at: AwareDatetime
    capacity: int
    price_cents: int
    tickets_sold: int = 0

    @computed_field
    @property
    def available(self) -> int:
        return self.capacity - self.tickets_sold


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    customer_email: EmailStr
    quantity: int = Field(ge=1, le=10, strict=True)


class BookingStatus(StrEnum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Booking(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    event_id: UUID
    customer_email: EmailStr
    quantity: int
    total_cents: int
    status: BookingStatus = BookingStatus.CONFIRMED
    created_at: AwareDatetime = Field(default_factory=utcnow)
    cancelled_at: AwareDatetime | None = None


class Health(BaseModel):
    status: str
    version: str
