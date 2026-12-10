from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    Gradebook,
    Pagination,
    get_current_user,
    get_group_service,
    require_role,
    require_staff,
)
from app.models import UserRole
from app.schemas.common import Page
from app.schemas.grade import GradebookRowRead
from app.schemas.group import GroupIn, GroupRead
from app.services.group_service import GroupService

# Reading groups: any logged-in user (teachers pick a group in the gradebook).
router = APIRouter(prefix="/groups", tags=["groups"], dependencies=[Depends(get_current_user)])

admin_only = [Depends(require_role(UserRole.ADMIN))]
Service = Annotated[GroupService, Depends(get_group_service)]


@router.get("")
def list_groups(service: Service, page: Pagination) -> Page[GroupRead]:
    items, total = service.list_page(page.limit, page.offset)
    return Page(
        items=[GroupRead.model_validate(group) for group in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{group_id}")
def get_group(group_id: int, service: Service) -> GroupRead:
    return GroupRead.model_validate(service.get(group_id))


@router.get("/{group_id}/gradebook", dependencies=[Depends(require_staff)])
def get_group_gradebook(
    group_id: int, subject_id: Annotated[int, Query()], gradebook: Gradebook
) -> list[GradebookRowRead]:
    """Every grade row of the group's students for one subject (all semesters)."""
    return [
        GradebookRowRead.from_grade(g) for g in gradebook.get_group_gradebook(group_id, subject_id)
    ]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_group(data: GroupIn, service: Service) -> GroupRead:
    return GroupRead.model_validate(service.create(data))


@router.put("/{group_id}", dependencies=admin_only)
def update_group(group_id: int, data: GroupIn, service: Service) -> GroupRead:
    return GroupRead.model_validate(service.update(group_id, data))


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_group(group_id: int, service: Service) -> None:
    service.delete(group_id)
