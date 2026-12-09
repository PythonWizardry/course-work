from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import Pagination, get_current_user, get_group_service, require_role
from app.models import UserRole
from app.schemas.common import Page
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


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_group(data: GroupIn, service: Service) -> GroupRead:
    return GroupRead.model_validate(service.create(data))


@router.put("/{group_id}", dependencies=admin_only)
def update_group(group_id: int, data: GroupIn, service: Service) -> GroupRead:
    return GroupRead.model_validate(service.update(group_id, data))


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_group(group_id: int, service: Service) -> None:
    service.delete(group_id)
