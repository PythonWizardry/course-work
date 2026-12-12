"""GET /teachers/me/grades: the rows a teacher may record, wherever the student is now."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import login
from tests.test_gradebook_facade import EXAM, World

URL = "/api/v1/teachers/me/grades"


@pytest.fixture
def world(db_session: Session) -> World:
    """t1: Databases sem 3 and Algebra sem 4 for KN-21. t2: Databases sem 3 for KN-22."""
    world = World(db_session)
    world.open(semester=3)
    world.open(semester=4, subject=world.light_subject)
    world.facade.open_gradebook(
        world.other_group.id, world.subject.id, world.other_teacher.id, 3, EXAM
    )
    return world


def get(client: TestClient, **params: int) -> list[dict]:
    response = client.get(URL, params=params, headers=login(client, "t1@example.edu"))
    assert response.status_code == 200, response.text
    return response.json()


def test_teacher_sees_only_the_rows_assigned_to_them(client: TestClient, world: World):
    rows = get(client)

    assert len(rows) == 6
    assert {row["teacher_id"] for row in rows} == {world.teacher.id}
    row = next(r for r in rows if r["student_id"] == world.students[0].id and r["semester"] == 3)
    assert (row["student_name"], row["group_name"], row["subject_name"]) == (
        "S0",
        "KN-21",
        "Databases",
    )


def test_rows_can_be_filtered_by_subject_and_semester(client: TestClient, world: World):
    assert {r["subject_name"] for r in get(client, subject_id=world.light_subject.id)} == {
        "Algebra"
    }
    assert [r["semester"] for r in get(client, semester=3)] == [3, 3, 3]


def test_a_moved_student_stays_in_the_list_under_the_new_group(client: TestClient, world: World):
    world.students[0].group = world.other_group

    moved = [r for r in get(client) if r["student_id"] == world.students[0].id]

    assert len(moved) == 2
    assert {r["group_name"] for r in moved} == {"KN-22"}


def test_students_cannot_use_it(client: TestClient, world: World):
    assert client.get(URL, headers=login(client, "s0@example.edu")).status_code == 403


def test_admin_cannot_use_it(client: TestClient, admin_headers):
    assert client.get(URL, headers=admin_headers).status_code == 403
