from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.models import ScheduleSlot

# Uppercase, so "101a" and "101A" are the same room for the conflict check.
Room = Annotated[str, Field(min_length=1, max_length=20), AfterValidator(str.upper)]


class ScheduleSlotIn(BaseModel):
    """A class in the weekly schedule: who, what, where and when."""

    model_config = ConfigDict(str_strip_whitespace=True)

    group_id: int
    subject_id: int
    teacher_id: int
    room: Room = Field(examples=["101"])
    day_of_week: int = Field(ge=1, le=6, description="1 = Monday ... 6 = Saturday")
    pair_number: int = Field(ge=1, le=8)


class ScheduleSlotRead(BaseModel):
    """A slot with the names a timetable needs, not only the ids."""

    id: int
    group_id: int
    group_name: str
    subject_id: int
    subject_name: str
    teacher_id: int
    teacher_name: str
    room: str
    day_of_week: int
    pair_number: int

    @classmethod
    def from_slot(cls, slot: ScheduleSlot) -> "ScheduleSlotRead":
        # Ids come from the related objects: right after an update the FK columns
        # (slot.group_id, ...) still hold the old values until the flush.
        return cls(
            id=slot.id,
            group_id=slot.group.id,
            group_name=slot.group.name,
            subject_id=slot.subject.id,
            subject_name=slot.subject.name,
            teacher_id=slot.teacher.id,
            teacher_name=slot.teacher.full_name,
            room=slot.room,
            day_of_week=slot.day_of_week,
            pair_number=slot.pair_number,
        )
