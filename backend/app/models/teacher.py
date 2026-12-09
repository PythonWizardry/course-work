from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Teacher(Base):
    __tablename__ = "teachers"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    full_name: Mapped[str] = mapped_column(String(150))
    position: Mapped[str] = mapped_column(String(100))
    department: Mapped[str] = mapped_column(String(150))

    # lazy="joined": the user is loaded in the same query, so listing teachers
    # doesn't run one extra query per teacher.
    user: Mapped["User"] = relationship(lazy="joined")
