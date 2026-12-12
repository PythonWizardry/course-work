"""GET /reports/{type}: JSON, CSV, filters and access."""

import csv
from io import StringIO

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import login
from tests.test_gradebook_facade import World

URL = "/api/v1/reports"


@pytest.fixture
def world(db_session: Session) -> World:
    """S0 in KN-21 has one debt; the other students have no grades yet."""
    world = World(db_session)
    grade = world.row_of(world.open(), world.students[0])
    world.facade.record_grade(grade.id, world.teacher.id, 40)
    return world


def test_report_is_returned_as_a_table(client: TestClient, admin_headers, world: World):
    response = client.get(f"{URL}/academic-debts", headers=admin_headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["title"] == "Academic debts"
    assert body["columns"][:2] == ["group", "student"]
    assert [(row["student"], row["score"]) for row in body["rows"]] == [("S0", 40)]


def test_filters_are_passed_to_the_report(client: TestClient, admin_headers, world: World):
    response = client.get(
        f"{URL}/group-performance",
        params={"group_id": world.other_group.id},
        headers=admin_headers,
    )

    assert [row["group"] for row in response.json()["rows"]] == ["KN-22"]


def test_report_can_be_downloaded_as_csv(client: TestClient, admin_headers, world: World):
    world.students[0].full_name = "Коваленко, Олег"  # Cyrillic and a comma

    response = client.get(f"{URL}/academic-debts?format=csv", headers=admin_headers)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["content-disposition"] == 'attachment; filename="academic-debts.csv"'
    assert response.content.startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
    assert [(row["student"], row["score"]) for row in rows] == [("Коваленко, Олег", "40")]


def test_csv_leaves_a_missing_value_empty(client: TestClient, admin_headers, world: World):
    response = client.get(f"{URL}/teacher-statistics?format=csv", headers=admin_headers)

    assert response.text.splitlines()[2] == "t2,D,0,"


@pytest.mark.parametrize(
    "query", ["unknown", "academic-debts?format=xml", "group-performance?year_of_study=7"]
)
def test_bad_request_values_are_rejected(client: TestClient, admin_headers, query: str):
    assert client.get(f"{URL}/{query}", headers=admin_headers).status_code == 422


def test_reports_need_a_login(client: TestClient):
    assert client.get(f"{URL}/academic-debts").status_code == 401


@pytest.mark.parametrize("email", ["t1@example.edu", "s0@example.edu"])
def test_reports_are_for_the_admin_only(client: TestClient, world: World, email: str):
    response = client.get(f"{URL}/academic-debts", headers=login(client, email))

    assert response.status_code == 403
