from enum import StrEnum


class UserRole(StrEnum):
    """PostgreSQL type `user_role`."""

    ADMIN = "ADMIN"
    TEACHER = "TEACHER"
    STUDENT = "STUDENT"


class AssessmentType(StrEnum):
    """PostgreSQL type `assessment_type`."""

    CREDIT = "CREDIT"
    EXAM = "EXAM"


class GradeStatus(StrEnum):
    """PostgreSQL type `grade_state`.

    Named GradeStatus in Python because `GradeState` is the State-pattern class.
    """

    NOT_GRADED = "NOT_GRADED"
    PASSED = "PASSED"
    DEBT = "DEBT"
    COMMISSION = "COMMISSION"
