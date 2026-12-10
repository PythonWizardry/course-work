import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.average_strategies import (
    AverageStrategyName,
    CreditWeightedAverageStrategy,
    SimpleAverageStrategy,
)
from app.models import SystemSetting, User, UserRole
from app.repositories import SqlAlchemyRepository
from app.services.settings_service import SettingsService

URL = "/api/v1/settings"
DEFAULTS = {"pass_threshold": 60, "average_strategy": "credit_weighted"}


def new_service(db_session: Session) -> SettingsService:
    return SettingsService(SqlAlchemyRepository(db_session, SystemSetting))


def stored(db_session: Session) -> dict[str, SystemSetting]:
    return {s.key: s for s in db_session.scalars(select(SystemSetting))}


# --- SettingsService ---


def test_service_falls_back_to_defaults_when_rows_are_missing(db_session: Session) -> None:
    service = new_service(db_session)

    assert service.pass_threshold() == 60
    assert service.average_strategy_name() is AverageStrategyName.CREDIT_WEIGHTED


def test_service_reads_stored_values(db_session: Session) -> None:
    db_session.add_all(
        [
            SystemSetting(key="pass_threshold", value="75", description="d"),
            SystemSetting(key="average_strategy", value="semester", description="d"),
        ]
    )
    db_session.flush()
    service = new_service(db_session)

    assert service.pass_threshold() == 75
    assert service.average_strategy_name() is AverageStrategyName.SEMESTER


def test_service_average_strategy_follows_the_setting(db_session: Session) -> None:
    service = new_service(db_session)
    assert isinstance(service.average_strategy(), CreditWeightedAverageStrategy)  # default

    db_session.add(SystemSetting(key="average_strategy", value="simple", description="d"))
    db_session.flush()

    assert isinstance(service.average_strategy(), SimpleAverageStrategy)


def test_service_update_creates_missing_rows_with_descriptions(db_session: Session) -> None:
    admin = User(email="a@example.edu", password_hash="x", role=UserRole.ADMIN)
    db_session.add(admin)
    db_session.flush()

    new_service(db_session).update(70, AverageStrategyName.SIMPLE, updated_by=admin)

    rows = stored(db_session)
    assert rows["pass_threshold"].value == "70"
    assert rows["average_strategy"].value == "simple"
    assert rows["pass_threshold"].description  # a readable description, not empty
    assert rows["pass_threshold"].updated_by is admin


# --- GET /settings ---


def test_get_requires_login(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_get_returns_defaults_on_an_empty_database(client: TestClient, admin_headers: dict) -> None:
    response = client.get(URL, headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == DEFAULTS


# --- PUT /settings ---


def test_put_updates_the_settings(client: TestClient, admin_headers: dict) -> None:
    body = {"pass_threshold": 75, "average_strategy": "semester"}

    response = client.put(URL, json=body, headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == body
    assert client.get(URL, headers=admin_headers).json() == body


def test_put_changes_what_the_service_reports(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    client.put(
        URL, json={"pass_threshold": 90, "average_strategy": "simple"}, headers=admin_headers
    )

    service = new_service(db_session)
    assert service.pass_threshold() == 90
    assert service.average_strategy_name() is AverageStrategyName.SIMPLE


def test_put_records_who_changed_it_and_when(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    client.put(
        URL, json={"pass_threshold": 75, "average_strategy": "simple"}, headers=admin_headers
    )

    admin = db_session.scalar(select(User).where(User.email == "admin@example.edu"))
    rows = stored(db_session)
    assert set(rows) == {"pass_threshold", "average_strategy"}
    for row in rows.values():
        assert row.updated_by is admin
        assert row.updated_at is not None


def test_put_twice_updates_the_same_rows(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    client.put(
        URL, json={"pass_threshold": 75, "average_strategy": "simple"}, headers=admin_headers
    )
    client.put(
        URL, json={"pass_threshold": 80, "average_strategy": "semester"}, headers=admin_headers
    )

    rows = stored(db_session)
    assert len(rows) == 2
    assert rows["pass_threshold"].value == "80"


@pytest.mark.parametrize(
    "body",
    [
        {"pass_threshold": 0, "average_strategy": "simple"},
        {"pass_threshold": 101, "average_strategy": "simple"},
        {"pass_threshold": "abc", "average_strategy": "simple"},
        {"pass_threshold": 60, "average_strategy": "median"},
        {"pass_threshold": 60},
        {"average_strategy": "simple"},
    ],
    ids=["zero", "over 100", "not a number", "unknown strategy", "no strategy", "no threshold"],
)
def test_put_with_invalid_data_is_422_and_changes_nothing(
    client: TestClient, admin_headers: dict, body: dict
) -> None:
    response = client.put(URL, json=body, headers=admin_headers)

    assert response.status_code == 422
    assert client.get(URL, headers=admin_headers).json() == DEFAULTS


# --- access: admin only ---


def test_teacher_cannot_read_or_change_settings(client: TestClient, teacher_headers: dict) -> None:
    body = {"pass_threshold": 50, "average_strategy": "simple"}

    assert client.get(URL, headers=teacher_headers).status_code == 403
    assert client.put(URL, json=body, headers=teacher_headers).status_code == 403


def test_put_without_login_is_401(client: TestClient) -> None:
    body = {"pass_threshold": 50, "average_strategy": "simple"}

    assert client.put(URL, json=body).status_code == 401
