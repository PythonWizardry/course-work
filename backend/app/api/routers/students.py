from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Pagination, get_student_service, require_role
from app.models import UserRole
from app.schemas.common import Page
from app.schemas.student import StudentCreate, StudentRead, StudentUpdate
from app.services.student_service import StudentService

# Managing students (emails included) is for the dean's office only.
router = APIRouter(
    prefix="/students",
    tags=["students"],
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)

Service = Annotated[StudentService, Depends(get_student_service)]


@router.get("")
def list_students(
    service: Service,
    page: Pagination,
    group_id: int | None = None,
    faculty: str | None = None,
    year_of_study: Annotated[int | None, Query(ge=1, le=6)] = None,
) -> Page[StudentRead]:
    """List students; the filters (by group, faculty, year of study) can be combined."""
    items, total = service.list_page(page.limit, page.offset, group_id, faculty, year_of_study)
    return Page(
        items=[StudentRead.model_validate(student) for student in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{student_id}")
def get_student(student_id: int, service: Service) -> StudentRead:
    return StudentRead.model_validate(service.get(student_id))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_student(data: StudentCreate, service: Service) -> StudentRead:
    """Create a student together with their login account (role STUDENT)."""
    return StudentRead.model_validate(service.create(data))


@router.put("/{student_id}")
def update_student(student_id: int, data: StudentUpdate, service: Service) -> StudentRead:
    return StudentRead.model_validate(service.update(student_id, data))


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int, service: Service) -> None:
    """Delete the student and their login account."""
    service.delete(student_id)
