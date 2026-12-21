"""Thin HTTP-layer tests: routing, auth and error mapping. Full API coverage lives in the
ticket-api-tests repo, which runs against a real server."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from ticket_api.config import DEFAULT_LOCAL_KEY, Settings

EVENT = {
    "name": "Concert",
    "venue": "Arena",
    "starts_at": (datetime.now(UTC) + timedelta(days=10)).isoformat(),
    "capacity": 2,
    "price_cents": 1000,
}


def test_health_needs_no_key(client):
    client.headers.pop("X-API-Key")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_missing_key_returns_401(client):
    client.headers.pop("X-API-Key")
    response = client.get("/events")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "ApiKey"


def test_wrong_key_returns_401(client):
    assert client.get("/events", headers={"X-API-Key": "wrong"}).status_code == 401


def test_booking_flow_and_error_mapping(client):
    event = client.post("/events", json=EVENT).json()
    booking = client.post(
        f"/events/{event['id']}/bookings",
        json={"customer_email": "fan@example.com", "quantity": 2},
    )
    assert booking.status_code == 201

    sold_out = client.post(
        f"/events/{event['id']}/bookings",
        json={"customer_email": "fan@example.com", "quantity": 1},
    )
    assert sold_out.status_code == 409

    assert client.post(f"/bookings/{booking.json()['id']}/cancel").status_code == 200
    assert client.get(f"/bookings/{booking.json()['id']}").json()["status"] == "cancelled"
    assert client.get(f"/events/{uuid4()}").status_code == 404


def test_settings_read_keys_from_env(monkeypatch):
    monkeypatch.setenv("TICKET_API_KEYS", " a , b ,")
    assert Settings.from_env().api_keys == ("a", "b")


def test_settings_default_to_local_key(monkeypatch):
    monkeypatch.delenv("TICKET_API_KEYS", raising=False)
    assert Settings.from_env().api_keys == (DEFAULT_LOCAL_KEY,)


def test_settings_reject_empty_key_list(monkeypatch):
    monkeypatch.setenv("TICKET_API_KEYS", " , ")
    with pytest.raises(ValueError):
        Settings.from_env()
