"""HTTP tests: slot CRUD (admin), GET /schedule and GET /schedule/me."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Student, UserRole
from tests.conftest import login, make_user
from tests.test_schedule_service import World as BaseWorld

URL = "/api/v1/schedule"
SLOTS = f"{URL}/slots"
ME = f"{URL}/me"


class World(BaseWorld):
    """The service-test world plus a student of KN-21 and a login per role."""

    def __init__(self, session: Session, client: TestClient) -> None:
        super().__init__(session)
        self.client = client
        student_user = make_user(session, "s1@example.edu", UserRole.STUDENT)
        session.add(
            Student(user=student_user, full_name="S1", record_book_no="RB-1", group=self.group)
        )
        make_user(session, "admin@example.edu", UserRole.ADMIN)
        self.admin = login(client, "admin@example.edu")
        self.teacher_auth = login(client, "t1@example.edu")
        self.student_auth = login(client, "s1@example.edu")

    def body(self, **overrides: Any) -> dict[str, Any]:
        return self.data(**overrides).model_dump()

    def create(self, **overrides: Any) -> dict[str, Any]:
        response = self.client.post(SLOTS, json=self.body(**overrides), headers=self.admin)
        assert response.status_code == 201, response.text
        return response.json()

    def other_slot(self, **overrides: Any) -> dict[str, Any]:
        """A slot for the other group, teacher and room."""
        fields = {
            "group_id": self.other_group.id,
            "teacher_id": self.other_teacher.id,
            "room": "202",
        }
        return self.create(**(fields | overrides))


@pytest.fixture
def world(db_session: Session, client: TestClient) -> World:
    return World(db_session, client)


def times(slots: list[dict[str, Any]]) -> list[tuple[int, int]]:
    return [(s["day_of_week"], s["pair_number"]) for s in slots]


# --- admin CRUD ---


def test_admin_creates_a_slot_with_names(world: World) -> None:
    slot = world.create()

    assert slot["group_name"] == "KN-21"
    assert slot["subject_name"] == "Databases"
    assert slot["teacher_name"] == "Iryna Melnyk"
    assert (slot["room"], slot["day_of_week"], slot["pair_number"]) == ("101", 1, 1)
    assert world.client.get(f"{SLOTS}/{slot['id']}", headers=world.admin).json() == slot


def test_create_with_a_clash_is_409(world: World) -> None:
    world.create()

    response = world.client.post(SLOTS, json=world.body(), headers=world.admin)

    assert response.status_code == 409
    assert "KN-21" in response.json()["detail"]


def test_admin_lists_slots_in_pages(world: World) -> None:
    for pair in (1, 2, 3):
        world.create(pair_number=pair)

    body = world.client.get(f"{SLOTS}?limit=2&offset=2", headers=world.admin).json()

    assert body["total"] == 3
    assert times(body["items"]) == [(1, 3)]


def test_update_can_keep_its_own_time(world: World) -> None:
    slot = world.create()

    response = world.client.put(
        f"{SLOTS}/{slot['id']}", json=world.body(room="999"), headers=world.admin
    )

    assert response.status_code == 200
    assert response.json()["room"] == "999"


def test_update_returns_the_new_group_and_teacher(world: World) -> None:
    slot = world.create()
    body = world.body(group_id=world.other_group.id, teacher_id=world.other_teacher.id)

    updated = world.client.put(f"{SLOTS}/{slot['id']}", json=body, headers=world.admin).json()

    assert updated["group_id"] == world.other_group.id
    assert updated["group_name"] == "KN-22"
    assert updated["teacher_id"] == world.other_teacher.id
    assert updated["teacher_name"] == "Oleh Kovalenko"
    stored = world.client.get(f"{SLOTS}/{slot['id']}", headers=world.admin).json()
    assert stored == updated


@pytest.mark.parametrize(
    ("clash_on", "message"),
    [("group_id", "Group 'KN-22'"), ("teacher_id", "Oleh Kovalenko"), ("room", "Room 202")],
)
def test_update_into_a_clash_is_409_and_changes_nothing(
    world: World, clash_on: str, message: str
) -> None:
    other = world.other_slot()  # Monday, pair 1
    slot = world.create(pair_number=2)
    taken = {
        "group_id": world.other_group.id,
        "teacher_id": world.other_teacher.id,
        "room": other["room"],
    }
    body = world.body(**{clash_on: taken[clash_on]})  # moves the slot to pair 1

    response = world.client.put(f"{SLOTS}/{slot['id']}", json=body, headers=world.admin)

    assert response.status_code == 409
    assert message in response.json()["detail"]
    unchanged = world.client.get(f"{SLOTS}/{slot['id']}", headers=world.admin).json()
    assert unchanged == slot


def test_admin_deletes_a_slot_and_the_time_is_free_again(world: World) -> None:
    slot = world.create()

    response = world.client.delete(f"{SLOTS}/{slot['id']}", headers=world.admin)

    assert response.status_code == 204
    assert world.client.get(f"{SLOTS}/{slot['id']}", headers=world.admin).status_code == 404
    world.create()


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_unknown_slot_is_404(world: World, method: str) -> None:
    kwargs = {"json": world.body()} if method == "put" else {}

    response = world.client.request(method, f"{SLOTS}/999999", headers=world.admin, **kwargs)

    assert response.status_code == 404


def test_create_with_unknown_teacher_is_404(world: World) -> None:
    body = world.body() | {"teacher_id": 999_999}

    assert world.client.post(SLOTS, json=body, headers=world.admin).status_code == 404


def test_create_validates_the_body(world: World) -> None:
    body = world.body() | {"day_of_week": 7}

    assert world.client.post(SLOTS, json=body, headers=world.admin).status_code == 422


@pytest.mark.parametrize("who", ["teacher_auth", "student_auth"])
@pytest.mark.parametrize(
    ("method", "path"),
    [("get", ""), ("get", "/1"), ("post", ""), ("put", "/1"), ("delete", "/1")],
)
def test_managing_slots_is_admin_only(world: World, who: str, method: str, path: str) -> None:
    kwargs = {"json": world.body()} if method in ("post", "put") else {}

    response = world.client.request(method, f"{SLOTS}{path}", headers=getattr(world, who), **kwargs)

    assert response.status_code == 403


@pytest.mark.parametrize("url", [URL, ME, SLOTS])
def test_schedule_requires_login(world: World, url: str) -> None:
    assert world.client.get(url).status_code == 401


# --- GET /schedule ---


@pytest.mark.parametrize("who", ["admin", "teacher_auth", "student_auth"])
def test_anyone_logged_in_reads_a_group_week_in_time_order(world: World, who: str) -> None:
    world.create(day_of_week=2, pair_number=1)
    world.create(day_of_week=1, pair_number=3)
    world.create(day_of_week=1, pair_number=1)
    world.other_slot(day_of_week=4)

    response = world.client.get(f"{URL}?group_id={world.group.id}", headers=getattr(world, who))

    assert response.status_code == 200
    assert times(response.json()) == [(1, 1), (1, 3), (2, 1)]


def test_teacher_week_has_only_that_teacher(world: World) -> None:
    world.create()
    world.other_slot()

    slots = world.client.get(
        f"{URL}?teacher_id={world.other_teacher.id}", headers=world.admin
    ).json()

    assert [s["group_name"] for s in slots] == ["KN-22"]


@pytest.mark.parametrize("query", ["", "?group_id=1&teacher_id=1"])
def test_exactly_one_filter_is_required(world: World, query: str) -> None:
    assert world.client.get(f"{URL}{query}", headers=world.admin).status_code == 422


@pytest.mark.parametrize("query", ["?group_id=999999", "?teacher_id=999999"])
def test_week_of_an_unknown_owner_is_404(world: World, query: str) -> None:
    assert world.client.get(f"{URL}{query}", headers=world.admin).status_code == 404


# --- GET /schedule/me ---


def test_student_sees_the_week_of_their_group(world: World) -> None:
    world.create(pair_number=2)
    world.other_slot()

    slots = world.client.get(ME, headers=world.student_auth).json()

    assert [s["group_name"] for s in slots] == ["KN-21"]


def test_teacher_sees_their_own_classes(world: World) -> None:
    world.create()
    world.create(group_id=world.other_group.id, pair_number=2)
    world.other_slot(pair_number=3)

    slots = world.client.get(ME, headers=world.teacher_auth).json()

    assert times(slots) == [(1, 1), (1, 2)]
    assert {s["teacher_name"] for s in slots} == {"Iryna Melnyk"}


def test_admin_has_no_own_schedule(world: World) -> None:
    assert world.client.get(ME, headers=world.admin).status_code == 403


@pytest.mark.parametrize("role", [UserRole.STUDENT, UserRole.TEACHER])
def test_account_without_a_profile_gets_403(
    world: World, db_session: Session, role: UserRole
) -> None:
    make_user(db_session, "ghost@example.edu", role)
    ghost = login(world.client, "ghost@example.edu")

    assert world.client.get(ME, headers=ghost).status_code == 403
