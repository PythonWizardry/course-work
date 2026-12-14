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
    ScheduleSlot,
    Student,
    Subject,
    Teacher,
    User,
    UserRole,
)
from tests.conftest import login, make_user

URL = "/api/v1/teachers"
PASSWORD = "teacher-pass-1"


def teacher_body(email: str = "ivan@example.edu", **overrides: Any) -> dict[str, Any]:
    return {
        "email": email,
        "password": PASSWORD,
        "full_name": "Ivan Petrenko",
        "position": "Associate Professor",
        "department": "Software Engineering",
    } | overrides


def create_teacher(
    client: TestClient, headers: dict[str, str], email: str = "ivan@example.edu"
) -> dict:
    response = client.post(URL, json=teacher_body(email), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


# --- access: the whole router is admin-only ---


def test_requires_login(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_teacher_and_student_cannot_use_the_teachers_api(
    client: TestClient, admin_headers: dict, teacher_headers: dict, db_session: Session
) -> None:
    created = create_teacher(client, admin_headers)
    make_user(db_session, "s@example.edu", role=UserRole.STUDENT)
    student_headers = login(client, "s@example.edu")

    for headers in (teacher_headers, student_headers):
        assert client.get(URL, headers=headers).status_code == 403
        assert client.get(f"{URL}/{created['id']}", headers=headers).status_code == 403
        assert (
            client.post(URL, json=teacher_body("x@example.edu"), headers=headers).status_code == 403
        )
        assert client.delete(f"{URL}/{created['id']}", headers=headers).status_code == 403


# --- create ---


def test_create_returns_flat_teacher_without_password(
    client: TestClient, admin_headers: dict
) -> None:
    response = client.post(URL, json=teacher_body(), headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "id": body["id"],
        "email": "ivan@example.edu",
        "is_active": True,
        "full_name": "Ivan Petrenko",
        "position": "Associate Professor",
        "department": "Software Engineering",
    }


def test_created_teacher_can_log_in_with_role_teacher(
    client: TestClient, admin_headers: dict
) -> None:
    create_teacher(client, admin_headers)

    login = client.post(
        "/api/v1/auth/login", data={"username": "ivan@example.edu", "password": PASSWORD}
    )
    me = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"}
    )

    assert login.status_code == 200
    assert me.json()["role"] == "TEACHER"


def test_create_stores_a_hash_not_the_password(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    create_teacher(client, admin_headers)

    user = db_session.scalar(select(User).where(User.email == "ivan@example.edu"))

    assert user is not None
    assert user.password_hash != PASSWORD
    assert user.verify_password(PASSWORD)


def test_create_lowercases_the_email(client: TestClient, admin_headers: dict) -> None:
    response = client.post(URL, json=teacher_body("Ivan@Example.EDU"), headers=admin_headers)

    assert response.json()["email"] == "ivan@example.edu"


def test_create_with_taken_email_is_409_even_in_other_case(
    client: TestClient, admin_headers: dict
) -> None:
    create_teacher(client, admin_headers, "ivan@example.edu")

    response = client.post(URL, json=teacher_body("IVAN@example.edu"), headers=admin_headers)

    assert response.status_code == 409


def test_create_with_email_of_another_role_is_409(client: TestClient, admin_headers: dict) -> None:
    # admin_headers created admin@example.edu
    response = client.post(URL, json=teacher_body("admin@example.edu"), headers=admin_headers)

    assert response.status_code == 409
    assert "already used" in response.json()["detail"]


def test_failed_create_leaves_no_orphan_user(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    client.post(URL, json=teacher_body("admin@example.edu"), headers=admin_headers)

    assert db_session.scalars(select(Teacher)).all() == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"password": "short"},
        {"full_name": "   "},
        {"position": ""},
        {"department": "D" * 151},
    ],
    ids=["bad email", "short password", "blank name", "empty position", "department too long"],
)
def test_create_with_invalid_data_is_422(
    client: TestClient, admin_headers: dict, overrides: dict
) -> None:
    response = client.post(URL, json=teacher_body(**overrides), headers=admin_headers)

    assert response.status_code == 422


# --- read / list ---


def test_get_returns_the_teacher(client: TestClient, admin_headers: dict) -> None:
    teacher = create_teacher(client, admin_headers)

    response = client.get(f"{URL}/{teacher['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == teacher


def test_get_missing_teacher_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.get(f"{URL}/999999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Teacher with id 999999 not found"


def test_list_is_paginated_with_total(client: TestClient, admin_headers: dict) -> None:
    for i in range(5):
        create_teacher(client, admin_headers, f"t{i}@example.edu")

    response = client.get(URL, params={"limit": 2, "offset": 1}, headers=admin_headers)

    body = response.json()
    assert [t["email"] for t in body["items"]] == ["t1@example.edu", "t2@example.edu"]
    assert (body["total"], body["limit"], body["offset"]) == (5, 2, 1)


# --- update ---


def test_update_replaces_profile_fields(client: TestClient, admin_headers: dict) -> None:
    teacher = create_teacher(client, admin_headers)
    new_data = {
        "email": "ivan@example.edu",
        "full_name": "Ivan P. Petrenko",
        "position": "Professor",
        "department": "Applied Mathematics",
    }

    response = client.put(f"{URL}/{teacher['id']}", json=new_data, headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == {"id": teacher["id"], "is_active": True, **new_data}


def test_update_email_changes_the_login(client: TestClient, admin_headers: dict) -> None:
    teacher = create_teacher(client, admin_headers)
    new_data = {k: v for k, v in teacher_body("new@example.edu").items() if k != "password"}

    client.put(f"{URL}/{teacher['id']}", json=new_data, headers=admin_headers)

    def log_in(email: str) -> int:
        return client.post(
            "/api/v1/auth/login", data={"username": email, "password": PASSWORD}
        ).status_code

    assert log_in("new@example.edu") == 200
    assert log_in("ivan@example.edu") == 401


def test_update_to_email_of_another_account_is_409(client: TestClient, admin_headers: dict) -> None:
    create_teacher(client, admin_headers, "a@example.edu")
    other = create_teacher(client, admin_headers, "b@example.edu")
    new_data = {k: v for k, v in teacher_body("a@example.edu").items() if k != "password"}

    response = client.put(f"{URL}/{other['id']}", json=new_data, headers=admin_headers)

    assert response.status_code == 409


def update_body(**overrides: Any) -> dict[str, Any]:
    """PUT body: the profile fields only, without password / is_active."""
    return {k: v for k, v in teacher_body().items() if k != "password"} | overrides


def try_login(client: TestClient, email: str, password: str) -> int:
    response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    return response.status_code


# --- update: is_active and password reset ---


def test_inactive_teacher_cannot_log_in(client: TestClient, admin_headers: dict) -> None:
    teacher = create_teacher(client, admin_headers)
    assert try_login(client, "ivan@example.edu", PASSWORD) == 200

    response = client.put(
        f"{URL}/{teacher['id']}", json=update_body(is_active=False), headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert try_login(client, "ivan@example.edu", PASSWORD) == 401


def test_deactivating_a_teacher_also_cuts_off_their_existing_token(
    client: TestClient, admin_headers: dict
) -> None:
    teacher = create_teacher(client, admin_headers)
    teacher_headers = login(client, "ivan@example.edu", PASSWORD)
    assert client.get("/api/v1/auth/me", headers=teacher_headers).status_code == 200

    client.put(f"{URL}/{teacher['id']}", json=update_body(is_active=False), headers=admin_headers)

    assert client.get("/api/v1/auth/me", headers=teacher_headers).status_code == 401


def test_teacher_can_be_reactivated(client: TestClient, admin_headers: dict) -> None:
    teacher = create_teacher(client, admin_headers)
    item_url = f"{URL}/{teacher['id']}"
    client.put(item_url, json=update_body(is_active=False), headers=admin_headers)

    client.put(item_url, json=update_body(is_active=True), headers=admin_headers)

    assert try_login(client, "ivan@example.edu", PASSWORD) == 200


def test_update_without_is_active_keeps_the_current_value(
    client: TestClient, admin_headers: dict
) -> None:
    teacher = create_teacher(client, admin_headers)
    item_url = f"{URL}/{teacher['id']}"
    client.put(item_url, json=update_body(is_active=False), headers=admin_headers)

    response = client.put(item_url, json=update_body(position="Professor"), headers=admin_headers)

    assert response.json()["is_active"] is False  # still inactive
    assert response.json()["position"] == "Professor"


def test_admin_can_reset_the_password(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    teacher = create_teacher(client, admin_headers)
    new_password = "brand-new-pass-2"

    response = client.put(
        f"{URL}/{teacher['id']}", json=update_body(password=new_password), headers=admin_headers
    )

    assert response.status_code == 200
    assert "password" not in response.json()
    assert try_login(client, "ivan@example.edu", new_password) == 200
    assert try_login(client, "ivan@example.edu", PASSWORD) == 401
    user = db_session.scalar(select(User).where(User.email == "ivan@example.edu"))
    assert user is not None
    assert user.password_hash != new_password  # stored hashed


def test_update_without_password_keeps_the_current_password(
    client: TestClient, admin_headers: dict
) -> None:
    teacher = create_teacher(client, admin_headers)

    client.put(
        f"{URL}/{teacher['id']}", json=update_body(position="Professor"), headers=admin_headers
    )

    assert try_login(client, "ivan@example.edu", PASSWORD) == 200


def test_update_with_too_short_password_is_422(client: TestClient, admin_headers: dict) -> None:
    teacher = create_teacher(client, admin_headers)

    response = client.put(
        f"{URL}/{teacher['id']}", json=update_body(password="short"), headers=admin_headers
    )

    assert response.status_code == 422
    assert try_login(client, "ivan@example.edu", PASSWORD) == 200  # unchanged


def test_update_missing_teacher_is_404(client: TestClient, admin_headers: dict) -> None:
    new_data = {k: v for k, v in teacher_body().items() if k != "password"}

    assert client.put(f"{URL}/999999", json=new_data, headers=admin_headers).status_code == 404


# --- delete ---


def test_delete_removes_teacher_and_login_account(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    teacher = create_teacher(client, admin_headers)

    response = client.delete(f"{URL}/{teacher['id']}", headers=admin_headers)

    assert response.status_code == 204
    assert client.get(f"{URL}/{teacher['id']}", headers=admin_headers).status_code == 404
    assert db_session.scalar(select(User).where(User.email == "ivan@example.edu")) is None


def test_delete_missing_teacher_is_404(client: TestClient, admin_headers: dict) -> None:
    assert client.delete(f"{URL}/999999", headers=admin_headers).status_code == 404


def test_delete_teacher_with_schedule_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    teacher = db_session.get(Teacher, create_teacher(client, admin_headers)["id"])
    db_session.add(
        ScheduleSlot(
            group=Group(name="KN-21", faculty="F", specialty="S", year_of_study=2),
            subject=Subject(name="Databases", ects_credits=5),
            teacher=teacher,
            room="101",
            day_of_week=1,
            pair_number=1,
        )
    )
    db_session.flush()

    response = client.delete(f"{URL}/{teacher.id}", headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Teacher 'Ivan Petrenko' has classes in the schedule; deactivate the teacher instead"
    )


def test_delete_teacher_with_grades_is_409_and_keeps_the_account(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    teacher = db_session.get(Teacher, create_teacher(client, admin_headers)["id"])
    db_session.add(
        Grade(
            student=Student(
                user=make_user(db_session, "s@example.edu", role=UserRole.STUDENT),
                group=Group(name="KN-21", faculty="F", specialty="S", year_of_study=2),
                full_name="S",
                record_book_no="RB-1",
            ),
            subject=Subject(name="Databases", ects_credits=5),
            teacher=teacher,
            type=AssessmentType.EXAM,
            semester=3,
            status=GradeStatus.NOT_GRADED,
        )
    )
    db_session.flush()

    response = client.delete(f"{URL}/{teacher.id}", headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Teacher 'Ivan Petrenko' has grades; deactivate the teacher instead"
    )
    assert client.get(f"{URL}/{teacher.id}", headers=admin_headers).status_code == 200
