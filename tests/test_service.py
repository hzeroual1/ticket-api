from datetime import timedelta
from uuid import uuid4

import pytest

from ticket_api.errors import (
    AlreadyCancelledError,
    EventStartedError,
    NotFoundError,
    SoldOutError,
)
from ticket_api.models import BookingCreate, BookingStatus


def booking(quantity: int = 1) -> BookingCreate:
    return BookingCreate(customer_email="fan@example.com", quantity=quantity)


def test_new_event_has_full_availability(make_event):
    event = make_event(capacity=50)
    assert event.tickets_sold == 0
    assert event.available == 50


def test_booking_reduces_availability(service, make_event):
    event = make_event(capacity=10)
    service.book(event.id, booking(3))
    assert service.get_event(event.id).available == 7


def test_booking_total_is_quantity_times_price(service, make_event):
    event = make_event(price_cents=1999)
    assert service.book(event.id, booking(4)).total_cents == 4 * 1999


def test_free_event_booking_costs_nothing(service, make_event):
    event = make_event(price_cents=0)
    assert service.book(event.id, booking(2)).total_cents == 0


def test_booking_last_seats_sells_out(service, make_event):
    event = make_event(capacity=5)
    service.book(event.id, booking(5))
    assert service.get_event(event.id).available == 0


def test_overbooking_is_rejected_and_state_unchanged(service, make_event):
    event = make_event(capacity=5)
    service.book(event.id, booking(4))
    with pytest.raises(SoldOutError, match="Only 1 tickets left"):
        service.book(event.id, booking(2))
    assert service.get_event(event.id).tickets_sold == 4


def test_booking_unknown_event_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.book(uuid4(), booking())


def test_booking_after_event_start_is_rejected(service, make_event, clock):
    event = make_event()
    clock.advance(timedelta(days=31))
    with pytest.raises(EventStartedError):
        service.book(event.id, booking())


def test_cancel_releases_seats(service, make_event):
    event = make_event(capacity=10)
    b = service.book(event.id, booking(6))
    cancelled = service.cancel(b.id)
    assert cancelled.status is BookingStatus.CANCELLED
    assert cancelled.cancelled_at is not None
    assert service.get_event(event.id).available == 10


def test_cancel_twice_is_rejected(service, make_event):
    event = make_event()
    b = service.book(event.id, booking())
    service.cancel(b.id)
    with pytest.raises(AlreadyCancelledError):
        service.cancel(b.id)
    assert service.get_event(event.id).tickets_sold == 0


def test_cancel_unknown_booking_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.cancel(uuid4())


def test_events_are_listed_by_start_time(service, make_event, clock):
    later = make_event(name="Later", starts_at=clock.now + timedelta(days=60))
    sooner = make_event(name="Sooner", starts_at=clock.now + timedelta(days=5))
    assert [e.id for e in service.list_events()] == [sooner.id, later.id]


def test_repository_returns_copies(service, make_event):
    event = make_event()
    fetched = service.get_event(event.id)
    fetched.tickets_sold = 999
    assert service.get_event(event.id).tickets_sold == 0
