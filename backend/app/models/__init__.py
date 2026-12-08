"""All models imported in one place, so `Base.metadata` knows every table (needed by Alembic)."""

from app.models.base import Base
from app.models.enums import AssessmentType, GradeStatus, UserRole
from app.models.group import Group
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.user import User

__all__ = [
    "AssessmentType",
    "Base",
    "GradeStatus",
    "Group",
    "Student",
    "Subject",
    "Teacher",
    "User",
    "UserRole",
]
