"""Domain errors. The app maps them to HTTP status codes in one place."""


class DomainError(Exception):
    """Base class for expected business errors."""


class NotFoundError(DomainError):
    """The requested resource does not exist (HTTP 404)."""


class ConflictError(DomainError):
    """The request clashes with the current state (HTTP 409)."""


class SoldOutError(ConflictError):
    pass


class AlreadyCancelledError(ConflictError):
    pass


class EventStartedError(ConflictError):
    pass
