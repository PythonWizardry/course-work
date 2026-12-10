"""HTTP tests for reading grades: /students/me/grades, /students/me/debts, group gradebook."""

from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Group, Subject, UserRole
from tests.conftest import login, make_user
from tests.test_grades_api import World as BaseWorld

ME_GRADES = "/api/v1/students/me/grades"
ME_DEBTS = "/api/v1/students/me/debts"


class World(BaseWorld):
    """The grades-API world plus a second subject, a second group and other students' logins."""

    def __init__(self, session: Session, client: TestClient) -> None:
        super().__init__(session, client)
        self.light_subject = Subject(name="Algebra", ects_credits=Decimal("1.0"))
        self.other_group = Group(name="KN-22", faculty="ICSIT", specialty="CS", year_of_study=2)
        session.add_all([self.light_subject, self.other_group])
        session.flush()
        self.student_auths = [login(client, f"s{n}@example.edu") for n in range(3)]

    def open_for(self, subject: Subject, semester: int = 3) -> list[dict[str, Any]]:
        response = self.client.post(
            "/api/v1/gradebooks",
            json=self.open_body(subject_id=subject.id, semester=semester),
            headers=self.admin,
        )
        assert response.status_code == 201, response.text
        return response.json()

    def row_of(self, sheet: list[dict[str, Any]], student_index: int) -> int:
        student_id = self.students[student_index].id
        return next(r["id"] for r in sheet if r["student_id"] == student_id)

    def gradebook_url(self, subject: Subject | None = None, group: Group | None = None) -> str:
        subject = subject or self.subject
        group = group or self.group
        return f"/api/v1/groups/{group.id}/gradebook?subject_id={subject.id}"


@pytest.fixture
def world(db_session: Session, client: TestClient) -> World:
    return World(db_session, client)


# --- GET /students/me/grades ---


def test_student_sees_own_grades_average_and_debts(world: World) -> None:
    main = world.open_for(world.subject)
    light = world.open_for(world.light_subject)
    world.record(world.row_of(main, 0), 90, world.teacher_auth)  # passed
    world.record(world.row_of(light, 0), 20, world.teacher_auth)  # debt
    world.record(world.row_of(main, 1), 100, world.teacher_auth)  # someone else's grade

    response = world.client.get(ME_GRADES, headers=world.student_auths[0])

    assert response.status_code == 200
    body = response.json()
    # credit_weighted by default: (90 * 5 + 20 * 1) / 6 = 78.33
    assert body["average_grade"] == 78.33
    assert body["debts_count"] == 1
    assert len(body["grades"]) == 2
    by_subject = {g["subject_name"]: g for g in body["grades"]}
    assert by_subject["Databases"]["score"] == 90
    assert by_subject["Databases"]["status"] == "PASSED"
    assert by_subject["Databases"]["ects_credits"] == 5.0
    assert by_subject["Databases"]["teacher_name"] == "t1@example.edu"
    assert by_subject["Algebra"]["is_debt"] is True
    assert {g["student_id"] for g in body["grades"]} == {world.students[0].id}


def test_student_without_grades_gets_an_empty_summary(world: World) -> None:
    response = world.client.get(ME_GRADES, headers=world.student_auths[0])

    assert response.status_code == 200
    assert response.json() == {"average_grade": None, "debts_count": 0, "grades": []}


# --- GET /students/me/debts ---


def test_student_sees_only_debts(world: World) -> None:
    main = world.open_for(world.subject)
    light = world.open_for(world.light_subject)
    world.record(world.row_of(main, 0), 90, world.teacher_auth)  # passed: not a debt
    world.record(world.row_of(light, 0), 20, world.teacher_auth)  # debt

    response = world.client.get(ME_DEBTS, headers=world.student_auths[0])

    assert response.status_code == 200
    debts = response.json()
    assert [d["subject_name"] for d in debts] == ["Algebra"]
    assert debts[0]["status"] == "DEBT"


def test_commission_is_listed_as_a_debt(world: World) -> None:
    grade_id = world.row_of(world.open_for(world.subject), 0)
    world.record(grade_id, 20, world.teacher_auth)
    world.record(grade_id, 30, world.teacher_auth)

    debts = world.client.get(ME_DEBTS, headers=world.student_auths[0]).json()

    assert [d["status"] for d in debts] == ["COMMISSION"]


def test_no_debts_gives_an_empty_list(world: World) -> None:
    assert world.client.get(ME_DEBTS, headers=world.student_auths[0]).json() == []


@pytest.mark.parametrize("url", [ME_GRADES, ME_DEBTS])
@pytest.mark.parametrize("who", ["admin", "teacher_auth"])
def test_me_endpoints_are_for_students_only(world: World, url: str, who: str) -> None:
    assert world.client.get(url, headers=getattr(world, who)).status_code == 403


@pytest.mark.parametrize("url", [ME_GRADES, ME_DEBTS])
def test_me_endpoints_require_login(world: World, url: str) -> None:
    assert world.client.get(url).status_code == 401


@pytest.mark.parametrize("url", [ME_GRADES, ME_DEBTS])
def test_student_account_without_a_student_profile_gets_403(
    world: World, db_session: Session, url: str
) -> None:
    make_user(db_session, "ghost@example.edu", UserRole.STUDENT)
    ghost = login(world.client, "ghost@example.edu")

    assert world.client.get(url, headers=ghost).status_code == 403


# --- GET /groups/{id}/gradebook ---


@pytest.mark.parametrize("who", ["admin", "teacher_auth", "other_teacher_auth"])
def test_staff_read_the_group_gradebook(world: World, who: str) -> None:
    sheet = world.open_for(world.subject)
    world.record(world.row_of(sheet, 0), 85, world.teacher_auth)

    response = world.client.get(world.gradebook_url(), headers=getattr(world, who))

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 3  # every student of the group, graded or not
    assert {r["student_name"] for r in rows} == {"S0", "S1", "S2"}
    assert {r["record_book_no"] for r in rows} == {"RB-0", "RB-1", "RB-2"}
    graded = next(r for r in rows if r["student_id"] == world.students[0].id)
    assert graded["status"] == "PASSED"
    assert graded["score"] == 85
    assert {r["status"] for r in rows if r is not graded} == {"NOT_GRADED"}


def test_gradebook_has_only_the_asked_subject(world: World) -> None:
    world.open_for(world.subject)
    world.open_for(world.light_subject)

    rows = world.client.get(world.gradebook_url(world.light_subject), headers=world.admin).json()

    assert len(rows) == 3
    assert {r["subject_id"] for r in rows} == {world.light_subject.id}


def test_gradebook_before_it_is_opened_is_empty(world: World) -> None:
    response = world.client.get(world.gradebook_url(), headers=world.admin)

    assert response.status_code == 200
    assert response.json() == []


def test_gradebook_of_another_group_does_not_include_these_students(world: World) -> None:
    world.open_for(world.subject)

    response = world.client.get(world.gradebook_url(group=world.other_group), headers=world.admin)

    assert response.json() == []


def test_students_cannot_read_the_gradebook(world: World) -> None:
    world.open_for(world.subject)

    response = world.client.get(world.gradebook_url(), headers=world.student_auth)

    assert response.status_code == 403


def test_gradebook_requires_login(world: World) -> None:
    assert world.client.get(world.gradebook_url()).status_code == 401


def test_gradebook_unknown_ids_are_404(world: World) -> None:
    group_id, subject_id = world.group.id, world.subject.id

    unknown_group = world.client.get(
        f"/api/v1/groups/999999/gradebook?subject_id={subject_id}", headers=world.admin
    )
    unknown_subject = world.client.get(
        f"/api/v1/groups/{group_id}/gradebook?subject_id=999999", headers=world.admin
    )

    assert unknown_group.status_code == 404
    assert unknown_subject.status_code == 404


def test_gradebook_needs_a_subject_id(world: World) -> None:
    response = world.client.get(f"/api/v1/groups/{world.group.id}/gradebook", headers=world.admin)

    assert response.status_code == 422
