from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import (
    Gradebook,
    Pagination,
    get_current_user,
    get_subject_service,
    require_role,
)
from app.models import UserRole
from app.schemas.common import Page
from app.schemas.subject import SubjectIn, SubjectRead
from app.services.subject_service import SubjectService

# Reading subjects: any logged-in user; changing them: admin only.
router = APIRouter(prefix="/subjects", tags=["subjects"], dependencies=[Depends(get_current_user)])

admin_only = [Depends(require_role(UserRole.ADMIN))]
Service = Annotated[SubjectService, Depends(get_subject_service)]


@router.get("")
def list_subjects(service: Service, page: Pagination) -> Page[SubjectRead]:
    items, total = service.list_page(page.limit, page.offset)
    return Page(
        items=[SubjectRead.model_validate(subject) for subject in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{subject_id}")
def get_subject(subject_id: int, service: Service) -> SubjectRead:
    return SubjectRead.model_validate(service.get(subject_id))


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_subject(data: SubjectIn, service: Service) -> SubjectRead:
    return SubjectRead.model_validate(service.create(data))


@router.put("/{subject_id}", dependencies=admin_only)
def update_subject(
    subject_id: int, data: SubjectIn, service: Service, gradebook: Gradebook
) -> SubjectRead:
    subject = service.update(subject_id, data)
    gradebook.recalculate_averages()  # the ECTS credits may have changed
    return SubjectRead.model_validate(subject)


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_subject(subject_id: int, service: Service) -> None:
    service.delete(subject_id)
