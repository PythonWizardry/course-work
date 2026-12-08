"""All models imported in one place, so `Base.metadata` knows every table (needed by Alembic)."""

from app.models.base import Base
from app.models.enums import AssessmentType, GradeStatus, UserRole
from app.models.grade import Grade
from app.models.group import Group
from app.models.schedule_slot import ScheduleSlot
from app.models.student import Student
from app.models.subject import Subject
from app.models.system_setting import SystemSetting
from app.models.teacher import Teacher
from app.models.user import User

__all__ = [
    "AssessmentType",
    "Base",
    "Grade",
    "GradeStatus",
    "Group",
    "ScheduleSlot",
    "Student",
    "Subject",
    "SystemSetting",
    "Teacher",
    "User",
    "UserRole",
]
