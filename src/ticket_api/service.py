"""Business rules: booking, overbooking protection, cancellation."""

import threading
from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from ticket_api.errors import (
    AlreadyCancelledError,
    EventStartedError,
    NotFoundError,
    SoldOutError,
)
from ticket_api.models import (
    Booking,
    BookingCreate,
    BookingStatus,
    Event,
    EventCreate,
    utcnow,
)
from ticket_api.repository import Repository


class TicketService:
    def __init__(self, repo: Repository, clock: Callable[[], datetime] = utcnow) -> None:
        self._repo = repo
        self._clock = clock
        # Serialises seat changes within one process. A distributed store needs
        # conditional writes instead (see project 2).
        self._lock = threading.Lock()

    def create_event(self, data: EventCreate) -> Event:
        event = Event(**data.model_dump())
        self._repo.save_event(event)
        return event

    def list_events(self) -> list[Event]:
        return self._repo.list_events()

    def get_event(self, event_id: UUID) -> Event:
        event = self._repo.get_event(event_id)
        if event is None:
            raise NotFoundError(f"Event {event_id} not found")
        return event

    def book(self, event_id: UUID, data: BookingCreate) -> Booking:
        with self._lock:
            event = self.get_event(event_id)
            if event.starts_at <= self._clock():
                raise EventStartedError("Event has already started")
            if data.quantity > event.available:
                raise SoldOutError(
                    f"Only {event.available} tickets left, {data.quantity} requested"
                )
            event.tickets_sold += data.quantity
            booking = Booking(
                event_id=event.id,
                customer_email=data.customer_email,
                quantity=data.quantity,
                total_cents=data.quantity * event.price_cents,
                created_at=self._clock(),
            )
            self._repo.save_event(event)
            self._repo.save_booking(booking)
            return booking

    def get_booking(self, booking_id: UUID) -> Booking:
        booking = self._repo.get_booking(booking_id)
        if booking is None:
            raise NotFoundError(f"Booking {booking_id} not found")
        return booking

    def cancel(self, booking_id: UUID) -> Booking:
        with self._lock:
            booking = self.get_booking(booking_id)
            if booking.status is BookingStatus.CANCELLED:
                raise AlreadyCancelledError("Booking is already cancelled")
            event = self.get_event(booking.event_id)
            event.tickets_sold -= booking.quantity
            booking.status = BookingStatus.CANCELLED
            booking.cancelled_at = self._clock()
            self._repo.save_event(event)
            self._repo.save_booking(booking)
            return booking
