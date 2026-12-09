from datetime import timedelta
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.database import get_db
from app.core.security import create_access_token, decode_access_token
from app.models import User, UserRole
from tests.conftest import TEST_PASSWORD, login, make_user

LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"


# --- POST /auth/login ---


def test_login_returns_token_for_the_user(client: TestClient, db_session: Session) -> None:
    user = make_user(db_session, "student@example.edu")

    response = client.post(LOGIN_URL, data={"username": user.email, "password": TEST_PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert decode_access_token(body["access_token"]) == user.id


def test_login_ignores_email_case(client: TestClient, db_session: Session) -> None:
    make_user(db_session, "student@example.edu")

    response = client.post(
        LOGIN_URL, data={"username": " Student@Example.EDU ", "password": TEST_PASSWORD}
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("student@example.edu", "wrong-password"),
        ("nobody@example.edu", TEST_PASSWORD),
    ],
    ids=["wrong password", "unknown email"],
)
def test_login_with_bad_credentials_is_401(
    client: TestClient, db_session: Session, email: str, password: str
) -> None:
    make_user(db_session, "student@example.edu")

    response = client.post(LOGIN_URL, data={"username": email, "password": password})

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_inactive_user_cannot_log_in(client: TestClient, db_session: Session) -> None:
    make_user(db_session, "old@example.edu", is_active=False)

    response = client.post(
        LOGIN_URL, data={"username": "old@example.edu", "password": TEST_PASSWORD}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


# --- GET /auth/me ---


def test_me_returns_current_user(client: TestClient, db_session: Session) -> None:
    user = make_user(db_session, "teacher@example.edu", role=UserRole.TEACHER)

    response = client.get(ME_URL, headers=login(client, user.email))

    assert response.status_code == 200
    assert response.json() == {
        "id": user.id,
        "email": "teacher@example.edu",
        "role": "TEACHER",
        "is_active": True,
    }


def test_me_without_token_is_401(client: TestClient) -> None:
    assert client.get(ME_URL).status_code == 401


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        create_access_token(1, expires_delta=timedelta(seconds=-1)),
    ],
    ids=["garbage", "expired"],
)
def test_me_with_invalid_token_is_401(client: TestClient, token: str) -> None:
    response = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_with_token_of_missing_user_is_401(client: TestClient) -> None:
    token = create_access_token(999_999)

    response = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_me_for_user_deactivated_after_login_is_401(
    client: TestClient, db_session: Session
) -> None:
    user = make_user(db_session, "student@example.edu")
    headers = login(client, user.email)
    user.is_active = False
    db_session.flush()

    assert client.get(ME_URL, headers=headers).status_code == 401


# --- require_role ---


@pytest.fixture
def role_client(db_session: Session) -> TestClient:
    """A tiny app with one admin-only route, to test require_role on its own."""
    app = FastAPI()

    @app.get("/admin-only")
    def admin_only(user: Annotated[User, Depends(require_role(UserRole.ADMIN))]) -> dict:
        return {"email": user.email}

    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def test_require_role_allows_matching_role(
    client: TestClient, role_client: TestClient, db_session: Session
) -> None:
    make_user(db_session, "admin@example.edu", role=UserRole.ADMIN)

    response = role_client.get("/admin-only", headers=login(client, "admin@example.edu"))

    assert response.status_code == 200
    assert response.json() == {"email": "admin@example.edu"}


@pytest.mark.parametrize("role", [UserRole.TEACHER, UserRole.STUDENT])
def test_require_role_rejects_other_roles_with_403(
    client: TestClient, role_client: TestClient, db_session: Session, role: UserRole
) -> None:
    make_user(db_session, "user@example.edu", role=role)

    response = role_client.get("/admin-only", headers=login(client, "user@example.edu"))

    assert response.status_code == 403


def test_require_role_without_token_is_401(role_client: TestClient) -> None:
    assert role_client.get("/admin-only").status_code == 401
