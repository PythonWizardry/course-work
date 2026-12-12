from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Group, ScheduleSlot, Subject, Teacher, UserRole
from tests.conftest import make_user

URL = "/api/v1/subjects"


def subject_body(name: str = "Databases", **overrides: Any) -> dict[str, Any]:
    return {"name": name, "ects_credits": 5.0} | overrides


def create_subject(client: TestClient, headers: dict[str, str], name: str = "Databases") -> dict:
    response = client.post(URL, json=subject_body(name), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


# --- access ---


def test_list_requires_login(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_teacher_can_read_subjects(
    client: TestClient, admin_headers: dict, teacher_headers: dict
) -> None:
    subject = create_subject(client, admin_headers)

    assert client.get(URL, headers=teacher_headers).status_code == 200
    assert client.get(f"{URL}/{subject['id']}", headers=teacher_headers).status_code == 200


def test_teacher_cannot_change_subjects(
    client: TestClient, admin_headers: dict, teacher_headers: dict
) -> None:
    subject = create_subject(client, admin_headers)
    item_url = f"{URL}/{subject['id']}"

    assert client.post(URL, json=subject_body("X"), headers=teacher_headers).status_code == 403
    assert client.put(item_url, json=subject_body(), headers=teacher_headers).status_code == 403
    assert client.delete(item_url, headers=teacher_headers).status_code == 403


# --- create / read ---


def test_create_returns_201_and_credits_as_a_number(
    client: TestClient, admin_headers: dict
) -> None:
    response = client.post(
        URL, json=subject_body("  Databases ", ects_credits=4.5), headers=admin_headers
    )

    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], "name": "Databases", "ects_credits": 4.5}
    assert isinstance(body["ects_credits"], float)  # a JSON number, not the string "4.5"


def test_get_returns_the_subject(client: TestClient, admin_headers: dict) -> None:
    subject = create_subject(client, admin_headers)

    response = client.get(f"{URL}/{subject['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == subject


def test_get_missing_subject_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.get(f"{URL}/999999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Subject with id 999999 not found"


def test_create_duplicate_name_is_409(client: TestClient, admin_headers: dict) -> None:
    create_subject(client, admin_headers, "Databases")

    response = client.post(URL, json=subject_body("Databases"), headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Subject 'Databases' already exists"


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": ""},
        {"name": "X" * 151},
        {"ects_credits": 0},
        {"ects_credits": -1},
        {"ects_credits": 100},  # 3 digits before the point: doesn't fit NUMERIC(3,1)
        {"ects_credits": 4.55},  # 2 digits after the point
    ],
    ids=["empty name", "name too long", "zero credits", "negative", "too big", "too precise"],
)
def test_create_with_invalid_data_is_422(
    client: TestClient, admin_headers: dict, overrides: dict
) -> None:
    response = client.post(URL, json=subject_body(**overrides), headers=admin_headers)

    assert response.status_code == 422


# --- list / pagination ---


def test_list_is_paginated_with_total(client: TestClient, admin_headers: dict) -> None:
    for i in range(5):
        create_subject(client, admin_headers, f"S-{i}")

    response = client.get(URL, params={"limit": 2, "offset": 3}, headers=admin_headers)

    assert response.status_code == 200
    body = response.json()
    assert [s["name"] for s in body["items"]] == ["S-3", "S-4"]
    assert (body["total"], body["limit"], body["offset"]) == (5, 2, 3)


# --- update ---


def test_update_replaces_fields(client: TestClient, admin_headers: dict) -> None:
    subject = create_subject(client, admin_headers, "Databases")

    response = client.put(
        f"{URL}/{subject['id']}",
        json=subject_body("Advanced Databases", ects_credits=6.5),
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": subject["id"],
        "name": "Advanced Databases",
        "ects_credits": 6.5,
    }


def test_update_keeping_same_name_is_allowed(client: TestClient, admin_headers: dict) -> None:
    subject = create_subject(client, admin_headers, "Databases")

    response = client.put(
        f"{URL}/{subject['id']}",
        json=subject_body("Databases", ects_credits=3.0),
        headers=admin_headers,
    )

    assert response.status_code == 200


def test_update_to_another_subjects_name_is_409(client: TestClient, admin_headers: dict) -> None:
    create_subject(client, admin_headers, "Databases")
    other = create_subject(client, admin_headers, "Networks")

    response = client.put(
        f"{URL}/{other['id']}", json=subject_body("Databases"), headers=admin_headers
    )

    assert response.status_code == 409


def test_update_missing_subject_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.put(f"{URL}/999999", json=subject_body(), headers=admin_headers)

    assert response.status_code == 404


# --- delete ---


def test_delete_returns_204_and_removes_subject(client: TestClient, admin_headers: dict) -> None:
    subject = create_subject(client, admin_headers)

    response = client.delete(f"{URL}/{subject['id']}", headers=admin_headers)

    assert response.status_code == 204
    assert client.get(f"{URL}/{subject['id']}", headers=admin_headers).status_code == 404


def test_delete_missing_subject_is_404(client: TestClient, admin_headers: dict) -> None:
    assert client.delete(f"{URL}/999999", headers=admin_headers).status_code == 404


def test_delete_subject_used_in_schedule_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    subject = db_session.get(Subject, create_subject(client, admin_headers)["id"])
    group = Group(name="KN-21", faculty="ICSIT", specialty="CS", year_of_study=2)
    teacher = Teacher(
        user=make_user(db_session, "t@example.edu", role=UserRole.TEACHER),
        full_name="T",
        position="Assistant",
        department="SE",
    )
    db_session.add(
        ScheduleSlot(
            group=group, subject=subject, teacher=teacher, room="101", day_of_week=1, pair_number=1
        )
    )
    db_session.flush()

    response = client.delete(f"{URL}/{subject.id}", headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "The operation conflicts with existing data"


def test_names_differing_only_by_case_are_duplicates(
    client: TestClient, admin_headers: dict
) -> None:
    create_subject(client, admin_headers, "Databases")

    response = client.post(URL, json=subject_body("databases"), headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Subject 'Databases' already exists"


def test_rename_to_another_name_in_other_case_is_409(
    client: TestClient, admin_headers: dict
) -> None:
    create_subject(client, admin_headers, "Databases")
    other = create_subject(client, admin_headers, "Algebra")

    response = client.put(
        f"{URL}/{other['id']}", json=subject_body("DATABASES"), headers=admin_headers
    )

    assert response.status_code == 409


def test_changing_the_case_of_own_name_is_allowed(client: TestClient, admin_headers: dict) -> None:
    item = create_subject(client, admin_headers, "Databases")

    response = client.put(
        f"{URL}/{item['id']}", json=subject_body("databases"), headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "databases"
