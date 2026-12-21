"""Storage. The service depends on the Repository protocol only, so project 2 can add a
DynamoDB implementation without touching business rules."""

from typing import Protocol
from uuid import UUID

from ticket_api.models import Booking, Event


class Repository(Protocol):
    def save_event(self, event: Event) -> None: ...
    def get_event(self, event_id: UUID) -> Event | None: ...
    def list_events(self) -> list[Event]: ...
    def save_booking(self, booking: Booking) -> None: ...
    def get_booking(self, booking_id: UUID) -> Booking | None: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self._events: dict[UUID, Event] = {}
        self._bookings: dict[UUID, Booking] = {}

    def save_event(self, event: Event) -> None:
        self._events[event.id] = event.model_copy()

    def get_event(self, event_id: UUID) -> Event | None:
        event = self._events.get(event_id)
        return event.model_copy() if event else None

    def list_events(self) -> list[Event]:
        return sorted((e.model_copy() for e in self._events.values()), key=lambda e: e.starts_at)

    def save_booking(self, booking: Booking) -> None:
        self._bookings[booking.id] = booking.model_copy()

    def get_booking(self, booking_id: UUID) -> Booking | None:
        booking = self._bookings.get(booking_id)
        return booking.model_copy() if booking else None
