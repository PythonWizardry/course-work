from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Group, ScheduleSlot, Student, Subject, Teacher, UserRole
from tests.conftest import make_user

URL = "/api/v1/groups"


def group_body(name: str = "KN-21", **overrides: Any) -> dict[str, Any]:
    return {
        "name": name,
        "faculty": "ICSIT",
        "specialty": "Computer Science",
        "year_of_study": 2,
    } | overrides


def create_group(client: TestClient, headers: dict[str, str], name: str = "KN-21") -> dict:
    response = client.post(URL, json=group_body(name), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


# --- access ---


def test_list_requires_login(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_teacher_can_read_groups(
    client: TestClient, admin_headers: dict, teacher_headers: dict
) -> None:
    group = create_group(client, admin_headers)

    assert client.get(URL, headers=teacher_headers).status_code == 200
    assert client.get(f"{URL}/{group['id']}", headers=teacher_headers).status_code == 200


def test_teacher_cannot_change_groups(
    client: TestClient, admin_headers: dict, teacher_headers: dict
) -> None:
    group = create_group(client, admin_headers)
    item_url = f"{URL}/{group['id']}"

    assert client.post(URL, json=group_body("X-1"), headers=teacher_headers).status_code == 403
    assert client.put(item_url, json=group_body(), headers=teacher_headers).status_code == 403
    assert client.delete(item_url, headers=teacher_headers).status_code == 403


# --- create / read ---


def test_create_returns_201_and_the_group(client: TestClient, admin_headers: dict) -> None:
    response = client.post(URL, json=group_body("  KN-21 "), headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], **group_body("KN-21")}  # name was stripped


def test_get_returns_the_group(client: TestClient, admin_headers: dict) -> None:
    group = create_group(client, admin_headers)

    response = client.get(f"{URL}/{group['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == group


def test_get_missing_group_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.get(f"{URL}/999999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Group with id 999999 not found"


def test_create_duplicate_name_is_409(client: TestClient, admin_headers: dict) -> None:
    create_group(client, admin_headers, "KN-21")

    response = client.post(URL, json=group_body("KN-21"), headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Group 'KN-21' already exists"


@pytest.mark.parametrize(
    "overrides",
    [
        {"year_of_study": 0},
        {"year_of_study": 7},
        {"name": ""},
        {"name": "X" * 21},
        {"faculty": "   "},
    ],
    ids=["year 0", "year 7", "empty name", "name too long", "blank faculty"],
)
def test_create_with_invalid_data_is_422(
    client: TestClient, admin_headers: dict, overrides: dict
) -> None:
    response = client.post(URL, json=group_body(**overrides), headers=admin_headers)

    assert response.status_code == 422


# --- list / pagination ---


def test_list_is_paginated_with_total(client: TestClient, admin_headers: dict) -> None:
    for i in range(5):
        create_group(client, admin_headers, f"G-{i}")

    response = client.get(URL, params={"limit": 2, "offset": 2}, headers=admin_headers)

    assert response.status_code == 200
    body = response.json()
    assert [g["name"] for g in body["items"]] == ["G-2", "G-3"]
    assert (body["total"], body["limit"], body["offset"]) == (5, 2, 2)


def test_list_uses_default_page(client: TestClient, admin_headers: dict) -> None:
    body = client.get(URL, headers=admin_headers).json()

    assert (body["items"], body["total"], body["limit"], body["offset"]) == ([], 0, 20, 0)


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_with_invalid_paging_is_422(
    client: TestClient, admin_headers: dict, params: dict
) -> None:
    assert client.get(URL, params=params, headers=admin_headers).status_code == 422


# --- update ---


def test_update_replaces_fields(client: TestClient, admin_headers: dict) -> None:
    group = create_group(client, admin_headers, "KN-21")
    new_data = group_body("KN-31", specialty="Software Engineering", year_of_study=3)

    response = client.put(f"{URL}/{group['id']}", json=new_data, headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == {"id": group["id"], **new_data}
    assert client.get(f"{URL}/{group['id']}", headers=admin_headers).json()["name"] == "KN-31"


def test_update_keeping_same_name_is_allowed(client: TestClient, admin_headers: dict) -> None:
    group = create_group(client, admin_headers, "KN-21")

    response = client.put(
        f"{URL}/{group['id']}", json=group_body("KN-21", year_of_study=3), headers=admin_headers
    )

    assert response.status_code == 200


def test_update_to_another_groups_name_is_409(client: TestClient, admin_headers: dict) -> None:
    create_group(client, admin_headers, "KN-21")
    other = create_group(client, admin_headers, "KN-22")

    response = client.put(f"{URL}/{other['id']}", json=group_body("KN-21"), headers=admin_headers)

    assert response.status_code == 409


def test_update_missing_group_is_404(client: TestClient, admin_headers: dict) -> None:
    response = client.put(f"{URL}/999999", json=group_body(), headers=admin_headers)

    assert response.status_code == 404


# --- delete ---


def test_delete_returns_204_and_removes_group(client: TestClient, admin_headers: dict) -> None:
    group = create_group(client, admin_headers)

    response = client.delete(f"{URL}/{group['id']}", headers=admin_headers)

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"{URL}/{group['id']}", headers=admin_headers).status_code == 404


def test_delete_missing_group_is_404(client: TestClient, admin_headers: dict) -> None:
    assert client.delete(f"{URL}/999999", headers=admin_headers).status_code == 404


def test_delete_group_with_students_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    group = create_group(client, admin_headers)
    user = make_user(db_session, "s@example.edu")
    db_session.add(Student(user=user, full_name="S", record_book_no="RB-1", group_id=group["id"]))
    db_session.flush()

    response = client.delete(f"{URL}/{group['id']}", headers=admin_headers)

    assert response.status_code == 409
    assert "has students" in response.json()["detail"]


def test_delete_group_used_in_schedule_is_409(
    client: TestClient, admin_headers: dict, db_session: Session
) -> None:
    # No explicit check in the service: the DB foreign key + IntegrityError handler catch it.
    group = db_session.get(Group, create_group(client, admin_headers)["id"])
    teacher = Teacher(
        user=make_user(db_session, "t@example.edu", role=UserRole.TEACHER),
        full_name="T",
        position="Assistant",
        department="SE",
    )
    subject = Subject(name="Databases", ects_credits=5)
    db_session.add(
        ScheduleSlot(
            group=group, subject=subject, teacher=teacher, room="101", day_of_week=1, pair_number=1
        )
    )
    db_session.flush()

    response = client.delete(f"{URL}/{group.id}", headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "The operation conflicts with existing data"


def test_names_differing_only_by_case_are_duplicates(
    client: TestClient, admin_headers: dict
) -> None:
    create_group(client, admin_headers, "KN-21")

    response = client.post(URL, json=group_body("kn-21"), headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Group 'KN-21' already exists"


def test_rename_to_another_name_in_other_case_is_409(
    client: TestClient, admin_headers: dict
) -> None:
    create_group(client, admin_headers, "KN-21")
    other = create_group(client, admin_headers, "KN-22")

    response = client.put(f"{URL}/{other['id']}", json=group_body("KN-21"), headers=admin_headers)

    assert response.status_code == 409


def test_changing_the_case_of_own_name_is_allowed(client: TestClient, admin_headers: dict) -> None:
    item = create_group(client, admin_headers, "KN-21")

    response = client.put(f"{URL}/{item['id']}", json=group_body("kn-21"), headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "kn-21"
