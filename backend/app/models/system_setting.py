from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class SystemSetting(Base):
    """Key-value system settings, e.g. `pass_threshold`, `average_strategy`."""

    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(255))
    # Column `updated_by` in the DB; the relationship below gets the class-diagram name.
    updated_by_id: Mapped[int | None] = mapped_column("updated_by", ForeignKey("users.id"))
    # Set by SQLAlchemy on INSERT and UPDATE (NOW() is evaluated by PostgreSQL).
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    updated_by: Mapped["User | None"] = relationship()
