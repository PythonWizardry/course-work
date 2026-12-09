from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import Pagination, get_teacher_service, require_role
from app.models import UserRole
from app.schemas.common import Page
from app.schemas.teacher import TeacherCreate, TeacherRead, TeacherUpdate
from app.services.teacher_service import TeacherService

# Everything about teachers (emails included) is for the dean's office only.
router = APIRouter(
    prefix="/teachers",
    tags=["teachers"],
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)

Service = Annotated[TeacherService, Depends(get_teacher_service)]


@router.get("")
def list_teachers(service: Service, page: Pagination) -> Page[TeacherRead]:
    items, total = service.list_page(page.limit, page.offset)
    return Page(
        items=[TeacherRead.model_validate(teacher) for teacher in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{teacher_id}")
def get_teacher(teacher_id: int, service: Service) -> TeacherRead:
    return TeacherRead.model_validate(service.get(teacher_id))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_teacher(data: TeacherCreate, service: Service) -> TeacherRead:
    """Create a teacher together with their login account (role TEACHER)."""
    return TeacherRead.model_validate(service.create(data))


@router.put("/{teacher_id}")
def update_teacher(teacher_id: int, data: TeacherUpdate, service: Service) -> TeacherRead:
    return TeacherRead.model_validate(service.update(teacher_id, data))


@router.delete("/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_teacher(teacher_id: int, service: Service) -> None:
    """Delete the teacher and their login account."""
    service.delete(teacher_id)
