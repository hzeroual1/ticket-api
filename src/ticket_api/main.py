"""FastAPI application. Run locally with: uvicorn ticket_api.main:app --reload"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse

from ticket_api import __version__
from ticket_api.auth import require_api_key
from ticket_api.config import Settings
from ticket_api.errors import ConflictError, NotFoundError
from ticket_api.models import Booking, BookingCreate, Event, EventCreate, Health
from ticket_api.repository import InMemoryRepository
from ticket_api.service import TicketService


def get_service(request: Request) -> TicketService:
    return request.app.state.service


ServiceDep = Annotated[TicketService, Depends(get_service)]

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.post("/events", status_code=status.HTTP_201_CREATED, response_model=Event)
def create_event(data: EventCreate, service: ServiceDep) -> Event:
    return service.create_event(data)


@router.get("/events", response_model=list[Event])
def list_events(service: ServiceDep) -> list[Event]:
    return service.list_events()


@router.get("/events/{event_id}", response_model=Event)
def get_event(event_id: UUID, service: ServiceDep) -> Event:
    return service.get_event(event_id)


@router.post(
    "/events/{event_id}/bookings",
    status_code=status.HTTP_201_CREATED,
    response_model=Booking,
)
def book(event_id: UUID, data: BookingCreate, service: ServiceDep) -> Booking:
    return service.book(event_id, data)


@router.get("/bookings/{booking_id}", response_model=Booking)
def get_booking(booking_id: UUID, service: ServiceDep) -> Booking:
    return service.get_booking(booking_id)


@router.post("/bookings/{booking_id}/cancel", response_model=Booking)
def cancel_booking(booking_id: UUID, service: ServiceDep) -> Booking:
    return service.cancel(booking_id)


def create_app(settings: Settings | None = None, service: TicketService | None = None) -> FastAPI:
    app = FastAPI(title="Event Ticket API", version=__version__)
    app.state.settings = settings or Settings.from_env()
    app.state.service = service or TicketService(InMemoryRepository())

    @app.exception_handler(NotFoundError)
    def not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ConflictError)
    def conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.get("/health", response_model=Health, tags=["ops"])
    def health() -> Health:
        return Health(status="ok", version=__version__)

    app.include_router(router)
    return app


app = create_app()
