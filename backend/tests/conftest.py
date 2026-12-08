"""Shared test fixtures: a separate test database, and a rolled-back session per test."""

from collections.abc import Iterator

import pytest
from sqlalchemy import URL, Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Base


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
        # A session.commit() in the code under test only releases a SAVEPOINT,
        # so the outer transaction can still be rolled back.
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        yield session
        session.close()
        transaction.rollback()
