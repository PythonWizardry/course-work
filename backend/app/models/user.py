from sqlalchemy import Enum, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core import security
from app.models.base import Base
from app.models.enums import UserRole


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())

    def verify_password(self, raw: str) -> bool:
        """Information Expert: the user holds its own password hash."""
        return security.verify_password(raw, self.password_hash)
