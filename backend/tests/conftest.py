"""Shared test fixtures: a separate test database, and a rolled-back session per test."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import URL, Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.database import SessionLocal, get_db
from app.core.security import hash_password
from app.main import app
from app.models import Base, User, UserRole


@pytest.fixture(scope="session", autouse=True)
def fast_password_hashing() -> Iterator[None]:
    """Same argon2 algorithm, but with cheap parameters: tests hash/verify hundreds of times.

    Production keeps pwdlib's recommended (slow, memory-hard) settings.
    """
    cheap = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(security, "_password_hash", cheap)
        yield


def get_test_database_url() -> URL:
    """The app's DATABASE_URL with `_test` appended to the DB name."""
    url = make_url(get_settings().database_url)
    return url.set(database=f"{url.database}_test")


def create_database_if_missing(url: URL) -> None:
    # CREATE DATABASE can't run inside a transaction, hence AUTOCOMMIT.
    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    server.dispose()


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Once per test run: a fresh schema in the test database."""
    url = get_test_database_url()
    create_database_if_missing(url)
    engine = create_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    """A session inside a transaction that is rolled back after the test.

    Each test starts with empty tables, and nothing a test writes is ever kept.
    """
    with engine.connect() as connection:
        transaction = connection.begin()
        # SessionLocal, so tests run with the app's session options (e.g. no autoflush).
        # A session.commit() in the code under test only releases a SAVEPOINT,
        # so the outer transaction can still be rolled back.
        session = SessionLocal(bind=connection, join_transaction_mode="create_savepoint")
        yield session
        session.close()
        transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """HTTP client for the app; every request uses the test's rolled-back session."""

    def override_get_db() -> Iterator[Session]:
        """Like get_db: commit after a request, roll back if it failed."""
        # Keep what the test has set up, so a failed request undoes only its own changes.
        db_session.commit()
        try:
            yield db_session
            db_session.commit()
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


TEST_PASSWORD = "test-password"


def make_user(
    session: Session, email: str, role: UserRole = UserRole.STUDENT, is_active: bool = True
) -> User:
    """Add a user with TEST_PASSWORD to the test session."""
    user = User(
        email=email, password_hash=hash_password(TEST_PASSWORD), role=role, is_active=is_active
    )
    session.add(user)
    session.flush()
    return user


def login(client: TestClient, email: str, password: str = TEST_PASSWORD) -> dict[str, str]:
    """Log in through the API and return the Authorization header."""
    response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client: TestClient, db_session: Session) -> dict[str, str]:
    make_user(db_session, "admin@example.edu", role=UserRole.ADMIN)
    return login(client, "admin@example.edu")


@pytest.fixture
def teacher_headers(client: TestClient, db_session: Session) -> dict[str, str]:
    make_user(db_session, "teacher@example.edu", role=UserRole.TEACHER)
    return login(client, "teacher@example.edu")
