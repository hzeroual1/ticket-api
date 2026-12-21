from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from ticket_api.models import BookingCreate, EventCreate

FUTURE = datetime.now(UTC) + timedelta(days=10)
VALID_EVENT = {
    "name": "Concert",
    "venue": "Arena",
    "starts_at": FUTURE,
    "capacity": 100,
    "price_cents": 4900,
}


def test_valid_event_is_accepted():
    assert EventCreate(**VALID_EVENT).capacity == 100


def test_event_names_are_trimmed():
    assert EventCreate(**VALID_EVENT | {"name": "  Concert  "}).name == "Concert"


@pytest.mark.parametrize(
    "override",
    [
        {"capacity": 0},
        {"capacity": 100_001},
        {"price_cents": -1},
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 121},
        {"starts_at": datetime.now(UTC) - timedelta(minutes=1)},
        {"starts_at": datetime(2099, 1, 1, 20, 0)},  # no timezone
        {"capacity": "100"},  # strings are not silently converted
        {"unexpected": "field"},
    ],
    ids=lambda o: next(iter(o)),
)
def test_invalid_event_is_rejected(override):
    with pytest.raises(ValidationError):
        EventCreate(**VALID_EVENT | override)


@pytest.mark.parametrize("quantity", [1, 10])
def test_booking_quantity_bounds_are_inclusive(quantity):
    assert BookingCreate(customer_email="a@example.com", quantity=quantity).quantity == quantity


@pytest.mark.parametrize("quantity", [0, 11])
def test_booking_quantity_outside_bounds_is_rejected(quantity):
    with pytest.raises(ValidationError):
        BookingCreate(customer_email="a@example.com", quantity=quantity)


def test_booking_requires_valid_email():
    with pytest.raises(ValidationError):
        BookingCreate(customer_email="not-an-email", quantity=1)
