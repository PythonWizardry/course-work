from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AssessmentType,
    Grade,
    GradeStatus,
    Group,
    Student,
    Subject,
    Teacher,
    User,
    UserRole,
)
from tests.conftest import login, make_user

URL = "/api/v1/students"
PASSWORD = "student-pass-1"


def make_group(
    session: Session, name: str = "KN-21", faculty: str = "ICSIT", year: int = 2
) -> Group:
    group = Group(name=name, faculty=faculty, specialty="Computer Science", year_of_study=year)
    session.add(group)
    session.flush()
    return group


def student_body(
    group_id: int, email: str = "anna@example.edu", **overrides: Any
) -> dict[str, Any]:
    return {
        "email": email,
        "password": PASSWORD,
        "full_name": "Anna Boiko",
        "record_book_no": "RB-0001",
        "group_id": group_id,
    } | overrides


def update_body(group_id: int, **overrides: Any) -> dict[str, Any]:
    """PUT body: the profile fields only, without password / is_active."""
    return {k: v for k, v in student_body(group_id).items() if k != "password"} | overrides


def create_student(
    client: TestClient,
    headers: dict[str, str],
    group_id: int,
    email: str = "anna@example.edu",
    record_book_no: str = "RB-0001",
) -> dict:
    body = student_body(group_id, email, record_book_no=record_book_no)
    response = client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def try_login(client: TestClient, email: str, password: str) -> int:
    response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    return response.status_code


# --- access: the whole router is admin-only ---


def test_requires_login(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_teacher_and_student_cannot_use_the_students_api(
    client: TestClient, admin_headers: dict, teacher_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    created = create_student(client, admin_headers, group.id)
    student_headers = login(client, "anna@example.edu", PASSWORD)

    for headers in (teacher_headers, student_headers):
        assert client.get(URL, headers=headers).status_code == 403
        assert client.get(f"{URL}/{created['id']}", headers=headers).status_code == 403
        body = student_body(group.id, "x@example.edu", record_book_no="RB-9")
        assert client.post(URL, json=body, headers=headers).status_code == 403
        assert client.delete(f"{URL}/{created['id']}", headers=headers).status_code == 403


# --- create ---


def test_create_returns_flat_student_with_group_and_readonly_fields(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session, "KN-21")

    response = client.post(URL, json=student_body(group.id), headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "id": body["id"],
        "email": "anna@example.edu",
        "is_active": True,
        "full_name": "Anna Boiko",
        "record_book_no": "RB-0001",
        "group_id": group.id,
        "group_name": "KN-21",
        "average_grade": None,
        "debts_count": 0,
    }


def test_created_student_can_log_in_with_role_student(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    create_student(client, admin_headers, make_group(db_session).id)

    headers = login(client, "anna@example.edu", PASSWORD)

    assert client.get("/api/v1/auth/me", headers=headers).json()["role"] == "STUDENT"


def test_create_stores_a_hash_not_the_password(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    create_student(client, admin_headers, make_group(db_session).id)

    user = db_session.scalar(select(User).where(User.email == "anna@example.edu"))

    assert user is not None
    assert user.password_hash != PASSWORD
    assert user.verify_password(PASSWORD)


def test_create_with_unknown_group_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.post(URL, json=student_body(999_999), headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Group with id 999999 not found"


def test_create_with_taken_email_is_409_even_in_other_case(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    create_student(client, admin_headers, group.id, "anna@example.edu", "RB-0001")

    body = student_body(group.id, "ANNA@example.edu", record_book_no="RB-0002")
    response = client.post(URL, json=body, headers=admin_headers)

    assert response.status_code == 409


def test_create_with_taken_record_book_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    create_student(client, admin_headers, group.id, "a@example.edu", "RB-0001")

    body = student_body(group.id, "b@example.edu", record_book_no="RB-0001")
    response = client.post(URL, json=body, headers=admin_headers)

    assert response.status_code == 409
    assert "RB-0001" in response.json()["detail"]


def test_failed_create_leaves_no_orphan_user(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    client.post(URL, json=student_body(999_999), headers=admin_headers)

    assert db_session.scalars(select(Student)).all() == []
    assert db_session.scalar(select(User).where(User.email == "anna@example.edu")) is None


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"password": "short"},
        {"full_name": "   "},
        {"record_book_no": ""},
        {"record_book_no": "R" * 21},
    ],
    ids=["bad email", "short password", "blank name", "empty record book", "record book too long"],
)
def test_create_with_invalid_data_is_422(
    client: TestClient, admin_headers: dict, db_session: Session, overrides: dict
) -> None:
    group = make_group(db_session)

    response = client.post(URL, json=student_body(group.id, **overrides), headers=admin_headers)

    assert response.status_code == 422


def test_create_without_group_is_422(client: TestClient, admin_headers: dict) -> None:
    body = {k: v for k, v in student_body(1).items() if k != "group_id"}

    assert client.post(URL, json=body, headers=admin_headers).status_code == 422


# --- read / list ---


def test_get_returns_the_student(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    student = create_student(client, admin_headers, make_group(db_session).id)

    response = client.get(f"{URL}/{student['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == student


def test_get_missing_student_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.get(f"{URL}/999999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Student with id 999999 not found"


def test_average_grade_is_returned_as_a_number(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    student = create_student(client, admin_headers, make_group(db_session).id)
    db_session.get(Student, student["id"]).average_grade = Decimal("87.50")
    db_session.flush()

    body = client.get(f"{URL}/{student['id']}", headers=admin_headers).json()

    assert body["average_grade"] == 87.5


def test_list_is_paginated_with_total(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    for i in range(5):
        create_student(client, admin_headers, group.id, f"s{i}@example.edu", f"RB-{i}")

    response = client.get(URL, params={"limit": 2, "offset": 1}, headers=admin_headers)

    body = response.json()
    assert [s["email"] for s in body["items"]] == ["s1@example.edu", "s2@example.edu"]
    assert (body["total"], body["limit"], body["offset"]) == (5, 2, 1)


# --- list filters ---


@pytest.fixture
def three_groups(client: TestClient, admin_headers: dict, db_session: Session) -> dict[str, int]:
    """Students a, b in KN-11 (ICSIT, year 1); c in KN-21 (ICSIT, 2); d in EL-11 (ELEC, 1)."""
    groups = {
        "KN-11": make_group(db_session, "KN-11", "ICSIT", 1),
        "KN-21": make_group(db_session, "KN-21", "ICSIT", 2),
        "EL-11": make_group(db_session, "EL-11", "ELEC", 1),
    }
    plan = [("KN-11", "a"), ("KN-11", "b"), ("KN-21", "c"), ("EL-11", "d")]
    for group_name, key in plan:
        create_student(client, admin_headers, groups[group_name].id, f"{key}@example.edu", key)
    return {name: group.id for name, group in groups.items()}


def emails(response: Any) -> list[str]:
    return [item["email"] for item in response.json()["items"]]


def test_filter_by_group(client: TestClient, admin_headers: dict, three_groups: dict) -> None:
    response = client.get(URL, params={"group_id": three_groups["KN-11"]}, headers=admin_headers)

    assert emails(response) == ["a@example.edu", "b@example.edu"]
    assert response.json()["total"] == 2


def test_filter_by_faculty(client: TestClient, admin_headers: dict, three_groups: dict) -> None:
    response = client.get(URL, params={"faculty": "ICSIT"}, headers=admin_headers)

    assert emails(response) == ["a@example.edu", "b@example.edu", "c@example.edu"]
    assert response.json()["total"] == 3


def test_filter_by_year_of_study(
    client: TestClient, admin_headers: dict, three_groups: dict
) -> None:
    response = client.get(URL, params={"year_of_study": 1}, headers=admin_headers)

    assert emails(response) == ["a@example.edu", "b@example.edu", "d@example.edu"]


def test_filters_combine(client: TestClient, admin_headers: dict, three_groups: dict) -> None:
    response = client.get(
        URL, params={"faculty": "ICSIT", "year_of_study": 1}, headers=admin_headers
    )

    assert emails(response) == ["a@example.edu", "b@example.edu"]


def test_group_filter_inside_a_faculty_filter(
    client: TestClient, admin_headers: dict, three_groups: dict
) -> None:
    params = {"group_id": three_groups["EL-11"], "faculty": "ICSIT"}  # EL-11 is not in ICSIT

    response = client.get(URL, params=params, headers=admin_headers)

    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_filter_with_no_matching_group_returns_empty_page(
    client: TestClient, admin_headers: dict, three_groups: dict
) -> None:
    response = client.get(URL, params={"faculty": "Law"}, headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_filters_work_with_pagination(
    client: TestClient, admin_headers: dict, three_groups: dict
) -> None:
    response = client.get(
        URL, params={"faculty": "ICSIT", "limit": 2, "offset": 2}, headers=admin_headers
    )

    assert emails(response) == ["c@example.edu"]
    assert response.json()["total"] == 3  # the total counts all matches, not just this page


@pytest.mark.parametrize("year", [0, 7])
def test_filter_with_invalid_year_is_422(
    client: TestClient, admin_headers: dict, year: int
) -> None:
    assert client.get(URL, params={"year_of_study": year}, headers=admin_headers).status_code == 422


# --- update ---


def test_update_replaces_profile_fields(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)
    new_data = update_body(group.id, full_name="Anna B. Boiko", record_book_no="RB-0099")

    response = client.put(f"{URL}/{student['id']}", json=new_data, headers=admin_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Anna B. Boiko"
    assert body["record_book_no"] == "RB-0099"


def test_update_can_move_the_student_to_another_group(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    old_group = make_group(db_session, "KN-21")
    new_group = make_group(db_session, "KN-31", year=3)
    student = create_student(client, admin_headers, old_group.id)

    response = client.put(
        f"{URL}/{student['id']}", json=update_body(new_group.id), headers=admin_headers
    )

    assert response.json()["group_id"] == new_group.id
    assert response.json()["group_name"] == "KN-31"


def test_update_to_unknown_group_is_404(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    student = create_student(client, admin_headers, make_group(db_session).id)

    response = client.put(
        f"{URL}/{student['id']}", json=update_body(999_999), headers=admin_headers
    )

    assert response.status_code == 404


def test_update_keeping_same_email_and_record_book_is_allowed(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)

    response = client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, full_name="New Name"),
        headers=admin_headers,
    )

    assert response.status_code == 200


def test_update_to_taken_record_book_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    create_student(client, admin_headers, group.id, "a@example.edu", "RB-1")
    other = create_student(client, admin_headers, group.id, "b@example.edu", "RB-2")

    response = client.put(
        f"{URL}/{other['id']}",
        json=update_body(group.id, email="b@example.edu", record_book_no="RB-1"),
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_update_to_taken_email_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    create_student(client, admin_headers, group.id, "a@example.edu", "RB-1")
    other = create_student(client, admin_headers, group.id, "b@example.edu", "RB-2")

    response = client.put(
        f"{URL}/{other['id']}",
        json=update_body(group.id, email="a@example.edu", record_book_no="RB-2"),
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_update_email_changes_the_login(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)

    client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, email="new@example.edu"),
        headers=admin_headers,
    )

    assert try_login(client, "new@example.edu", PASSWORD) == 200
    assert try_login(client, "anna@example.edu", PASSWORD) == 401


def test_update_missing_student_is_404(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)

    response = client.put(f"{URL}/999999", json=update_body(group.id), headers=admin_headers)

    assert response.status_code == 404


# --- update: is_active and password reset ---


def test_inactive_student_cannot_log_in(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)
    assert try_login(client, "anna@example.edu", PASSWORD) == 200

    response = client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, is_active=False),
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert try_login(client, "anna@example.edu", PASSWORD) == 401


def test_deactivating_a_student_also_cuts_off_their_existing_token(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)
    student_headers = login(client, "anna@example.edu", PASSWORD)
    assert client.get("/api/v1/auth/me", headers=student_headers).status_code == 200

    client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, is_active=False),
        headers=admin_headers,
    )

    assert client.get("/api/v1/auth/me", headers=student_headers).status_code == 401


def test_student_can_be_reactivated(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)
    item_url = f"{URL}/{student['id']}"
    client.put(item_url, json=update_body(group.id, is_active=False), headers=admin_headers)

    client.put(item_url, json=update_body(group.id, is_active=True), headers=admin_headers)

    assert try_login(client, "anna@example.edu", PASSWORD) == 200


def test_update_without_is_active_keeps_the_current_value(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)
    item_url = f"{URL}/{student['id']}"
    client.put(item_url, json=update_body(group.id, is_active=False), headers=admin_headers)

    response = client.put(
        item_url, json=update_body(group.id, full_name="Renamed"), headers=admin_headers
    )

    assert response.json()["is_active"] is False  # still inactive
    assert response.json()["full_name"] == "Renamed"


def test_admin_can_reset_the_password(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)
    new_password = "brand-new-pass-2"

    response = client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, password=new_password),
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert "password" not in response.json()
    assert try_login(client, "anna@example.edu", new_password) == 200
    assert try_login(client, "anna@example.edu", PASSWORD) == 401
    user = db_session.scalar(select(User).where(User.email == "anna@example.edu"))
    assert user is not None
    assert user.password_hash != new_password  # stored hashed


def test_update_without_password_keeps_the_current_password(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)

    client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, full_name="Renamed"),
        headers=admin_headers,
    )

    assert try_login(client, "anna@example.edu", PASSWORD) == 200


def test_update_with_too_short_password_is_422(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = make_group(db_session)
    student = create_student(client, admin_headers, group.id)

    response = client.put(
        f"{URL}/{student['id']}",
        json=update_body(group.id, password="short"),
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert try_login(client, "anna@example.edu", PASSWORD) == 200  # unchanged


# --- delete ---


def test_delete_removes_student_and_login_account(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    student = create_student(client, admin_headers, make_group(db_session).id)

    response = client.delete(f"{URL}/{student['id']}", headers=admin_headers)

    assert response.status_code == 204
    assert client.get(f"{URL}/{student['id']}", headers=admin_headers).status_code == 404
    assert db_session.scalar(select(User).where(User.email == "anna@example.edu")) is None


def test_delete_missing_student_is_404(client: TestClient, admin_headers: dict) -> None:
    assert client.delete(f"{URL}/999999", headers=admin_headers).status_code == 404


def test_delete_student_with_grades_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    student = db_session.get(
        Student, create_student(client, admin_headers, make_group(db_session).id)["id"]
    )
    db_session.add(
        Grade(
            student=student,
            subject=Subject(name="Databases", ects_credits=5),
            teacher=Teacher(
                user=make_user(db_session, "t@example.edu", role=UserRole.TEACHER),
                full_name="T",
                position="Assistant",
                department="SE",
            ),
            type=AssessmentType.EXAM,
            semester=3,
            score=80,
            attempt=1,
            status=GradeStatus.PASSED,
        )
    )
    db_session.flush()

    response = client.delete(f"{URL}/{student.id}", headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Student 'Anna Boiko' has grades; deactivate the student instead"
    )
    assert client.get(f"{URL}/{student.id}", headers=admin_headers).status_code == 200
