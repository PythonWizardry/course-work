"""GET /students/me and /teachers/me: everyone sees their own record."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import login
from tests.test_gradebook_facade import World

STUDENT_URL = "/api/v1/students/me"
TEACHER_URL = "/api/v1/teachers/me"


@pytest.fixture
def world(db_session: Session) -> World:
    return World(db_session)


def test_student_gets_their_own_profile(client: TestClient, world: World):
    student = world.students[1]

    response = client.get(STUDENT_URL, headers=login(client, "s1@example.edu"))

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["id"], body["full_name"], body["record_book_no"]) == (student.id, "S1", "RB-1")
    assert (body["group_id"], body["group_name"]) == (world.group.id, "KN-21")
    assert (body["average_grade"], body["debts_count"]) == (None, 0)


def test_teacher_gets_their_own_profile(client: TestClient, world: World):
    response = client.get(TEACHER_URL, headers=login(client, "t2@example.edu"))

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["id"], body["full_name"]) == (world.other_teacher.id, "t2")
    assert body["email"] == "t2@example.edu"


@pytest.mark.parametrize("url", [STUDENT_URL, TEACHER_URL])
def test_profile_needs_a_login(client: TestClient, url: str):
    assert client.get(url).status_code == 401


@pytest.mark.parametrize(
    ("url", "email"), [(STUDENT_URL, "t1@example.edu"), (TEACHER_URL, "s0@example.edu")]
)
def test_profile_of_another_role_is_forbidden(
    client: TestClient, world: World, url: str, email: str
):
    assert client.get(url, headers=login(client, email)).status_code == 403


@pytest.mark.parametrize("url", [STUDENT_URL, TEACHER_URL])
def test_admin_has_no_profile_record(client: TestClient, admin_headers, url: str):
    assert client.get(url, headers=admin_headers).status_code == 403
