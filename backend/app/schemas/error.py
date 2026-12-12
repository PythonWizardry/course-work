"""The shape of every error response."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str


class FieldError(BaseModel):
    field: str  # where the value was, e.g. "body.email" or "query.limit"
    message: str


class ValidationErrorResponse(ErrorResponse):
    """422: the request itself is invalid."""

    errors: list[FieldError] = []
