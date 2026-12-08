from pydantic import BaseModel, ConfigDict

from app.models import UserRole


class UserRead(BaseModel):
    """Public view of a user: never includes the password hash."""

    model_config = ConfigDict(from_attributes=True)  # can be built from a User model

    id: int
    email: str
    role: UserRole
    is_active: bool
