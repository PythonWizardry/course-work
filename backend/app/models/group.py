from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.student import Student


class Group(Base):
    __tablename__ = "groups"
    __table_args__ = (CheckConstraint("year_of_study BETWEEN 1 AND 6", name="year_of_study_range"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    faculty: Mapped[str] = mapped_column(String(150))
    specialty: Mapped[str] = mapped_column(String(150))
    year_of_study: Mapped[int] = mapped_column(SmallInteger)

    students: Mapped[list["Student"]] = relationship(back_populates="group")
