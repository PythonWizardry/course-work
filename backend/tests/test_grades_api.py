"""HTTP tests: POST /gradebooks (admin opens a sheet) and PUT /grades/{id} (teacher records)."""

from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Grade, GradeStatus, Group, Student, Subject, Teacher, UserRole
from tests.conftest import login, make_user

GRADEBOOKS = "/api/v1/gradebooks"
GRADES = "/api/v1/grades"


class World:
    """A group of 3 students, a subject, two teachers (with accounts) and a student account."""

    def __init__(self, session: Session, client: TestClient) -> None:
        self.session = session
        self.group = Group(name="KN-21", faculty="ICSIT", specialty="CS", year_of_study=2)
        self.subject = Subject(name="Databases", ects_credits=Decimal("5.0"))
        session.add_all([self.group, self.subject])
        session.flush()
        self.students = [self.add_student(n) for n in range(3)]
        self.teacher = self.add_teacher("t1@example.edu")
        self.other_teacher = self.add_teacher("t2@example.edu")
        make_user(session, "admin@example.edu", UserRole.ADMIN)
        self.admin = login(client, "admin@example.edu")
        self.teacher_auth = login(client, "t1@example.edu")
        self.other_teacher_auth = login(client, "t2@example.edu")
        self.student_auth = login(client, "s0@example.edu")
        self.client = client

    def add_student(self, n: int) -> Student:
        user = make_user(self.session, f"s{n}@example.edu", UserRole.STUDENT)
        student = Student(user=user, full_name=f"S{n}", record_book_no=f"RB-{n}", group=self.group)
        self.session.add(student)
        self.session.flush()
        return student

    def add_teacher(self, email: str) -> Teacher:
        user = make_user(self.session, email, UserRole.TEACHER)
        teacher = Teacher(user=user, full_name=email, position="Dr", department="D")
        self.session.add(teacher)
        self.session.flush()
        return teacher

    def open_body(self, **overrides: Any) -> dict[str, Any]:
        return {
            "group_id": self.group.id,
            "subject_id": self.subject.id,
            "teacher_id": self.teacher.id,
            "semester": 3,
            "type": "EXAM",
        } | overrides

    def open_sheet(self) -> list[dict[str, Any]]:
        response = self.client.post(GRADEBOOKS, json=self.open_body(), headers=self.admin)
        assert response.status_code == 201, response.text
        return response.json()

    def first_grade_id(self) -> int:
        return self.open_sheet()[0]["id"]

    def record(self, grade_id: int, score: int, headers: dict[str, str]) -> Any:
        return self.client.put(f"{GRADES}/{grade_id}", json={"score": score}, headers=headers)


@pytest.fixture
def world(db_session: Session, client: TestClient) -> World:
    return World(db_session, client)


# --- POST /gradebooks ---


def test_admin_opens_a_gradebook(world: World) -> None:
    response = world.client.post(GRADEBOOKS, json=world.open_body(), headers=world.admin)

    assert response.status_code == 201
    rows = response.json()
    assert {row["student_id"] for row in rows} == {s.id for s in world.students}
    for row in rows:
        assert row["status"] == "NOT_GRADED"
        assert row["score"] is None
        assert row["attempt"] == 1
        assert row["is_debt"] is False
        assert row["teacher_id"] == world.teacher.id
        assert row["subject_id"] == world.subject.id
        assert row["semester"] == 3
        assert row["type"] == "EXAM"


def test_opening_twice_returns_the_same_rows(world: World) -> None:
    first = world.open_sheet()
    second = world.open_sheet()

    assert sorted(r["id"] for r in second) == sorted(r["id"] for r in first)


@pytest.mark.parametrize("who", ["teacher_auth", "student_auth"])
def test_open_gradebook_is_admin_only(world: World, who: str) -> None:
    headers = getattr(world, who)

    response = world.client.post(GRADEBOOKS, json=world.open_body(), headers=headers)

    assert response.status_code == 403


def test_open_gradebook_requires_login(world: World) -> None:
    assert world.client.post(GRADEBOOKS, json=world.open_body()).status_code == 401


@pytest.mark.parametrize("field", ["group_id", "subject_id", "teacher_id"])
def test_open_gradebook_unknown_id_is_404(world: World, field: str) -> None:
    response = world.client.post(
        GRADEBOOKS, json=world.open_body(**{field: 999_999}), headers=world.admin
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "overrides", [{"semester": 0}, {"semester": 13}, {"type": "QUIZ"}, {"group_id": "x"}]
)
def test_open_gradebook_validates_the_body(world: World, overrides: dict[str, Any]) -> None:
    response = world.client.post(GRADEBOOKS, json=world.open_body(**overrides), headers=world.admin)

    assert response.status_code == 422


# --- PUT /grades/{id} ---


def test_assigned_teacher_records_a_grade(world: World, db_session: Session) -> None:
    grade_id = world.first_grade_id()

    response = world.record(grade_id, 85, world.teacher_auth)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == grade_id
    assert body["score"] == 85
    assert body["status"] == "PASSED"
    assert body["attempt"] == 1
    assert body["is_debt"] is False
    student = db_session.get(Student, body["student_id"])
    assert student is not None
    assert student.average_grade == Decimal("85.00")  # the observers ran
    assert student.debts_count == 0


def test_failing_score_is_a_debt_and_the_retake_passes(world: World, db_session: Session) -> None:
    grade_id = world.first_grade_id()

    failed = world.record(grade_id, 40, world.teacher_auth).json()
    assert failed["status"] == "DEBT"
    assert failed["is_debt"] is True

    retake = world.record(grade_id, 70, world.teacher_auth).json()
    assert retake["status"] == "PASSED"
    assert retake["attempt"] == 2
    assert retake["teacher_id"] == world.teacher.id
    student = db_session.get(Student, retake["student_id"])
    assert student is not None
    assert student.debts_count == 0


def test_another_teacher_gets_403_and_nothing_changes(world: World, db_session: Session) -> None:
    grade_id = world.first_grade_id()

    response = world.record(grade_id, 90, world.other_teacher_auth)

    assert response.status_code == 403
    grade = db_session.get(Grade, grade_id)
    assert grade is not None
    assert grade.status == GradeStatus.NOT_GRADED
    assert grade.score is None
    assert grade.teacher_id == world.teacher.id


def test_the_body_cannot_name_another_teacher(world: World) -> None:
    grade_id = world.first_grade_id()

    response = world.client.put(
        f"{GRADES}/{grade_id}",
        json={"score": 90, "teacher_id": world.teacher.id},
        headers=world.other_teacher_auth,
    )

    assert response.status_code == 403


@pytest.mark.parametrize("who", ["admin", "student_auth"])
def test_admin_and_student_get_403(world: World, who: str, db_session: Session) -> None:
    grade_id = world.first_grade_id()

    response = world.record(grade_id, 90, getattr(world, who))

    assert response.status_code == 403
    grade = db_session.get(Grade, grade_id)
    assert grade is not None
    assert grade.status == GradeStatus.NOT_GRADED


def test_role_is_checked_before_the_grade_is_looked_up(world: World) -> None:
    assert world.record(999_999, 90, world.admin).status_code == 403
    assert world.record(999_999, 90, world.student_auth).status_code == 403


def test_record_requires_login(world: World) -> None:
    grade_id = world.first_grade_id()

    response = world.client.put(f"{GRADES}/{grade_id}", json={"score": 90})

    assert response.status_code == 401


def test_teacher_account_without_a_teacher_profile_gets_403(
    world: World, db_session: Session
) -> None:
    grade_id = world.first_grade_id()
    make_user(db_session, "ghost@example.edu", UserRole.TEACHER)
    ghost = login(world.client, "ghost@example.edu")

    assert world.record(grade_id, 90, ghost).status_code == 403


def test_record_unknown_grade_is_404(world: World) -> None:
    assert world.record(999_999, 90, world.teacher_auth).status_code == 404


def test_recording_a_passed_grade_again_is_409(world: World) -> None:
    grade_id = world.first_grade_id()
    world.record(grade_id, 90, world.teacher_auth)

    response = world.record(grade_id, 100, world.teacher_auth)

    assert response.status_code == 409


@pytest.mark.parametrize("score", [-1, 101, "high", None])
def test_record_validates_the_score(world: World, score: Any) -> None:
    grade_id = world.first_grade_id()

    response = world.client.put(
        f"{GRADES}/{grade_id}", json={"score": score}, headers=world.teacher_auth
    )

    assert response.status_code == 422
