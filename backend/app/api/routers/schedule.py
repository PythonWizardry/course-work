from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import (
    MySchedule,
    Pagination,
    get_current_user,
    get_schedule_service,
    require_admin,
)
from app.schemas.common import Page
from app.schemas.schedule import ScheduleSlotIn, ScheduleSlotRead
from app.services.schedule_service import ScheduleService

# Reading a week: any logged-in user. Managing slots: admin only.
router = APIRouter(prefix="/schedule", tags=["schedule"], dependencies=[Depends(get_current_user)])

admin_only = [Depends(require_admin)]
Service = Annotated[ScheduleService, Depends(get_schedule_service)]


@router.get("")
def get_schedule(
    service: Service, group_id: int | None = None, teacher_id: int | None = None
) -> list[ScheduleSlotRead]:
    """One week of a group or of a teacher, ordered by day and pair."""
    if group_id is not None and teacher_id is None:
        slots = service.get_group_week(group_id)
    elif teacher_id is not None and group_id is None:
        slots = service.get_teacher_week(teacher_id)
    else:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Give exactly one of group_id or teacher_id",
        )
    return [ScheduleSlotRead.from_slot(slot) for slot in slots]


@router.get("/me")
def get_my_schedule(owner: MySchedule, service: Service) -> list[ScheduleSlotRead]:
    """My week: my group's classes as a student, my own classes as a teacher."""
    return get_schedule(service, group_id=owner.group_id, teacher_id=owner.teacher_id)


@router.get("/slots", dependencies=admin_only)
def list_slots(service: Service, page: Pagination) -> Page[ScheduleSlotRead]:
    items, total = service.list_page(page.limit, page.offset)
    return Page(
        items=[ScheduleSlotRead.from_slot(slot) for slot in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/slots/{slot_id}", dependencies=admin_only)
def get_slot(slot_id: int, service: Service) -> ScheduleSlotRead:
    return ScheduleSlotRead.from_slot(service.get(slot_id))


@router.post("/slots", status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_slot(data: ScheduleSlotIn, service: Service) -> ScheduleSlotRead:
    return ScheduleSlotRead.from_slot(service.add_slot(data))


@router.put("/slots/{slot_id}", dependencies=admin_only)
def update_slot(slot_id: int, data: ScheduleSlotIn, service: Service) -> ScheduleSlotRead:
    return ScheduleSlotRead.from_slot(service.update_slot(slot_id, data))


@router.delete("/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_slot(slot_id: int, service: Service) -> None:
    service.delete_slot(slot_id)
