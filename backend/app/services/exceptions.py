"""Errors raised by services. They know nothing about HTTP; app/api/errors.py maps them."""


class ServiceError(Exception):
    """Base class for expected business errors."""


class NotFoundError(ServiceError):
    def __init__(self, entity: str, id: int) -> None:
        super().__init__(f"{entity} with id {id} not found")


class ForbiddenError(ServiceError):
    """The user is logged in with the right role but may not do this to this record."""


class ConflictError(ServiceError):
    """The request conflicts with existing data, e.g. a duplicate name."""
