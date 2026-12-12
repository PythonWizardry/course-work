from fastapi import FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import DbSession
from app.api.errors import register_exception_handlers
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
    teachers,
)

app = FastAPI(title="Student Records System", version="0.1.0")

register_exception_handlers(app)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(groups.router, prefix="/api/v1")
app.include_router(subjects.router, prefix="/api/v1")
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
