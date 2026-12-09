from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.group import Group
    from app.models.user import User


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    full_name: Mapped[str] = mapped_column(String(150))
    record_book_no: Mapped[str] = mapped_column(String(20), unique=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    # Denormalized: kept up to date by the grade observers, never computed in routers.
    average_grade: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    debts_count: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")

    # lazy="joined": loaded in the same query, so listing students doesn't run extra queries.
    user: Mapped["User"] = relationship(lazy="joined")
    group: Mapped["Group"] = relationship(back_populates="students", lazy="joined")

    def has_debts(self) -> bool:
        # debts_count is None until the row is inserted (column defaults apply on INSERT).
        return bool(self.debts_count)
