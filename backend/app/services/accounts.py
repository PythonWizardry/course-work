"""Login-account rules shared by TeacherService and StudentService."""

from app.core.security import hash_password
from app.models import User
from app.repositories import IRepository
from app.services.exceptions import ConflictError


def ensure_email_is_free(users: IRepository[User], email: str) -> None:
    if users.count(email=email):
        raise ConflictError(f"Email '{email}' is already used by another account")


def update_account(
    users: IRepository[User],
    user: User,
    *,
    email: str,
    is_active: bool | None,
    password: str | None,
) -> None:
    """Apply an admin's changes to a login account.

    `is_active` and `password` are changed only when given (None = keep the current value).
    """
    if email != user.email:
        ensure_email_is_free(users, email)
        user.email = email
    if is_active is not None:
        user.is_active = is_active
    if password is not None:
        user.password_hash = hash_password(password)
