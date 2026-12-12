from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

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
