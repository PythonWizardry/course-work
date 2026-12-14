"""FastAPI dependencies shared by the routers."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.facades.gradebook import GradebookFacade, create_gradebook_facade
from app.models import (
    Grade,
    Group,
    ScheduleSlot,
    Student,
    Subject,
    SystemSetting,
    Teacher,
    User,
    UserRole,
)
from app.reports.factory import ReportFactory
from app.repositories import SqlAlchemyRepository
from app.services.auth_service import AuthService
from app.services.group_service import GroupService
from app.services.schedule_service import ScheduleService
from app.services.settings_service import SettingsService
from app.services.student_service import StudentService
from app.services.subject_service import SubjectService
from app.services.teacher_service import TeacherService

# Reads "Authorization: Bearer <token>"; tokenUrl tells Swagger UI where to log in.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# scope="function": get_db commits right after the route returns, BEFORE the response
# is sent, so a failed commit becomes an error response instead of a false "200 OK".
DbSession = Annotated[Session, Depends(get_db, scope="function")]


@dataclass
class PageParams:
    limit: int
    offset: int


def get_page_params(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PageParams:
    return PageParams(limit=limit, offset=offset)


Pagination = Annotated[PageParams, Depends(get_page_params)]


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(SqlAlchemyRepository(db, User))


def get_group_service(db: DbSession) -> GroupService:
    return GroupService(SqlAlchemyRepository(db, Group))


def get_subject_service(db: DbSession) -> SubjectService:
    return SubjectService(SqlAlchemyRepository(db, Subject))


def get_teacher_service(db: DbSession) -> TeacherService:
    return TeacherService(
        SqlAlchemyRepository(db, Teacher),
        SqlAlchemyRepository(db, User),
        SqlAlchemyRepository(db, Grade),
        SqlAlchemyRepository(db, ScheduleSlot),
    )


def get_settings_service(db: DbSession) -> SettingsService:
    return SettingsService(SqlAlchemyRepository(db, SystemSetting))


def get_student_service(db: DbSession) -> StudentService:
    return StudentService(
        SqlAlchemyRepository(db, Student),
        SqlAlchemyRepository(db, User),
        SqlAlchemyRepository(db, Group),
        SqlAlchemyRepository(db, Grade),
    )


def get_schedule_service(db: DbSession) -> ScheduleService:
    return ScheduleService(
        SqlAlchemyRepository(db, ScheduleSlot),
        SqlAlchemyRepository(db, Group),
        SqlAlchemyRepository(db, Subject),
        SqlAlchemyRepository(db, Teacher),
    )


def get_report_factory(db: DbSession) -> ReportFactory:
    return ReportFactory(db)


def get_gradebook_facade(db: DbSession) -> GradebookFacade:
    return create_gradebook_facade(db)


Gradebook = Annotated[GradebookFacade, Depends(get_gradebook_facade)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    """The user the token belongs to; 401 if the token is invalid or the user can't log in."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise credentials_error from None
    user = SqlAlchemyRepository(db, User).get(user_id)
    if user is None or not user.is_active:
        raise credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: UserRole) -> Callable[[User], User]:
    """Dependency factory that allows only the given roles.

    Usage: `Depends(require_role(UserRole.ADMIN))`.
    """

    def check_role(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough rights")
        return user

    return check_role


# One shared instance: FastAPI runs a dependency once per request, so a route can use
# `require_admin` (router-level check) and `AdminUser` (the admin as a parameter) together.
require_admin = require_role(UserRole.ADMIN)
AdminUser = Annotated[User, Depends(require_admin)]


def get_current_teacher(
    user: Annotated[User, Depends(require_role(UserRole.TEACHER))], db: DbSession
) -> Teacher:
    """The teacher profile of the logged-in teacher; 403 for any other role."""
    teachers = SqlAlchemyRepository(db, Teacher).list(user_id=user.id)
    if not teachers:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="This account has no teacher profile")
    return teachers[0]


CurrentTeacher = Annotated[Teacher, Depends(get_current_teacher)]


def get_current_student(
    user: Annotated[User, Depends(require_role(UserRole.STUDENT))], db: DbSession
) -> Student:
    """The student profile of the logged-in student; 403 for any other role."""
    students = SqlAlchemyRepository(db, Student).list(user_id=user.id)
    if not students:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="This account has no student profile")
    return students[0]


CurrentStudent = Annotated[Student, Depends(get_current_student)]

# Teachers and the dean's office; students are not allowed.
require_staff = require_role(UserRole.ADMIN, UserRole.TEACHER)


@dataclass
class ScheduleOwner:
    """Whose week to show: exactly one of the two ids is set."""

    group_id: int | None = None
    teacher_id: int | None = None


def get_my_schedule_owner(user: CurrentUser, db: DbSession) -> ScheduleOwner:
    """A student sees their group's week, a teacher their own; 403 for the admin."""
    if user.role == UserRole.STUDENT:
        return ScheduleOwner(group_id=get_current_student(user, db).group_id)
    if user.role == UserRole.TEACHER:
        return ScheduleOwner(teacher_id=get_current_teacher(user, db).id)
    raise HTTPException(status.HTTP_403_FORBIDDEN, detail="This account has no schedule of its own")


MySchedule = Annotated[ScheduleOwner, Depends(get_my_schedule_owner)]
