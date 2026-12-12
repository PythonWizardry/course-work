from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import DbSession
from app.api.errors import register_exception_handlers
from app.api.openapi import API_DESCRIPTION, TAGS
from app.api.routers import (
    auth,
    gradebooks,
    grades,
    groups,
    reports,
    schedule,
    settings,
    student_me,
    students,
    subjects,
    teacher_me,
    teachers,
)
from app.core.config import get_settings
from app.schemas.error import ValidationErrorResponse

app = FastAPI(
    title="Student Records System",
    version="0.1.0",
    description=API_DESCRIPTION,
    openapi_tags=TAGS,
    # Replaces FastAPI's default 422 schema in the docs with the shape we really send.
    responses={422: {"model": ValidationErrorResponse}},
)
# Lets the frontend, served from another port, call the API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Content-Disposition"],  # the file name of a CSV report
)

register_exception_handlers(app)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(groups.router, prefix="/api/v1")
app.include_router(subjects.router, prefix="/api/v1")
# Before teachers.router, for the same reason as student_me below.
app.include_router(teacher_me.router, prefix="/api/v1")
app.include_router(teachers.router, prefix="/api/v1")
# Before students.router, so "/students/me/..." is never read as "/students/{student_id}".
app.include_router(student_me.router, prefix="/api/v1")
app.include_router(students.router, prefix="/api/v1")
app.include_router(settings.router, prefix="/api/v1")
app.include_router(gradebooks.router, prefix="/api/v1")
app.include_router(grades.router, prefix="/api/v1")
app.include_router(schedule.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["health"])
def health(db: DbSession) -> dict[str, str]:
    """Check that the API is running and the database answers."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc
    return {"status": "ok", "database": "ok"}
