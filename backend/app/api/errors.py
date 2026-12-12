"""Turn errors into HTTP responses. The body is always JSON with a `detail` text.

FastAPI's HTTPException (401, 403, unknown URL, ...) already has that shape.
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, IntegrityError

from app.schemas.error import FieldError, ValidationErrorResponse
from app.services.exceptions import ConflictError, ForbiddenError, NotFoundError


def _not_found(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


def _forbidden(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_403_FORBIDDEN, content={"detail": str(exc)})


def _conflict(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


def _integrity_error(request: Request, exc: Exception) -> JSONResponse:
    # Safety net for DB constraints the services didn't check first (e.g. a foreign key).
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "The operation conflicts with existing data"},
    )


def _data_error(request: Request, exc: Exception) -> JSONResponse:
    # The DB can't hold a value from the request, e.g. an id of 99999999999.
    body = ValidationErrorResponse(detail="A value is out of range or has invalid characters")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content=body.model_dump()
    )


def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # The rejected input is left out on purpose: it may contain a password.
    body = ValidationErrorResponse(
        detail="Validation failed",
        errors=[
            FieldError(field=".".join(map(str, error["loc"])), message=error["msg"])
            for error in exc.errors()
        ],
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content=body.model_dump()
    )


def _internal_error(request: Request, exc: Exception) -> JSONResponse:
    # The server still logs the traceback; the client learns nothing about the internals.
    # Starlette sends this from outside CORSMiddleware, so it has no CORS header:
    # a browser app sees a 500 as a failed request and can't read the body.
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _internal_error)
    app.add_exception_handler(NotFoundError, _not_found)
    app.add_exception_handler(ForbiddenError, _forbidden)
    app.add_exception_handler(ConflictError, _conflict)
    app.add_exception_handler(IntegrityError, _integrity_error)
    app.add_exception_handler(DataError, _data_error)
