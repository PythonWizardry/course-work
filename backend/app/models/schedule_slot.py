from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.group import Group
    from app.models.subject import Subject
    from app.models.teacher import Teacher


class ScheduleSlot(Base):
    __tablename__ = "schedule_slots"
    __table_args__ = (
        # A group can't have two classes at the same time (DB-level guard).
        UniqueConstraint("group_id", "day_of_week", "pair_number"),
        CheckConstraint("day_of_week BETWEEN 1 AND 6", name="day_of_week_range"),
        CheckConstraint("pair_number BETWEEN 1 AND 8", name="pair_number_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"))
    room: Mapped[str] = mapped_column(String(20))
    day_of_week: Mapped[int] = mapped_column(SmallInteger)
    pair_number: Mapped[int] = mapped_column(SmallInteger)

    group: Mapped["Group"] = relationship()
    subject: Mapped["Subject"] = relationship()
    teacher: Mapped["Teacher"] = relationship()
