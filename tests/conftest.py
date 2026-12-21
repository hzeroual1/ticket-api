from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from ticket_api.config import Settings
from ticket_api.main import create_app
from ticket_api.models import EventCreate
from ticket_api.repository import InMemoryRepository
from ticket_api.service import TicketService

TEST_KEY = "unit-test-key"


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime.now(UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def service(clock: FakeClock) -> TicketService:
    return TicketService(InMemoryRepository(), clock=clock)


@pytest.fixture
def make_event(service: TicketService):
    def _make(**overrides):
        data = {
            "name": "Unit Test Concert",
            "venue": "Test Hall",
            "starts_at": datetime.now(UTC) + timedelta(days=30),
            "capacity": 10,
            "price_cents": 2500,
        } | overrides
        return service.create_event(EventCreate(**data))

    return _make


@pytest.fixture
def client(service: TicketService) -> TestClient:
    app = create_app(Settings(api_keys=(TEST_KEY,)), service)
    return TestClient(app, headers={"X-API-Key": TEST_KEY})
