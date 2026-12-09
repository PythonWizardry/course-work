from app.core.security import create_access_token
from app.models import User
from app.repositories import IRepository


class AuthService:
    def __init__(self, users: IRepository[User]) -> None:
        self.users = users

    def login(self, email: str, password: str) -> str | None:
        """Return an access token, or None if the credentials are wrong or the user is inactive.

        All failures look the same to the caller, so the API doesn't reveal which emails exist.
        """
        # Emails are stored lowercase, so "Ann@X.edu" can log in as "ann@x.edu".
        found = self.users.list(email=email.strip().lower())
        if not found:
            return None
        user = found[0]
        if not user.is_active or not user.verify_password(password):
            return None
        return create_access_token(user.id)
