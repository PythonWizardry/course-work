"""Tests for ScheduleService.add_slot: group / teacher / room conflicts."""

from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models import Group, ScheduleSlot, Subject, Teacher, UserRole
from app.repositories import SqlAlchemyRepository
from app.schemas.schedule import ScheduleSlotIn
from app.services.exceptions import ConflictError, NotFoundError
from app.services.schedule_service import ScheduleService
from tests.conftest import make_user


class World:
    """Two groups, two teachers, one subject and the service under test."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.group = Group(name="KN-21", faculty="ICSIT", specialty="CS", year_of_study=2)
        self.other_group = Group(name="KN-22", faculty="ICSIT", specialty="CS", year_of_study=2)
        self.subject = Subject(name="Databases", ects_credits=Decimal("5.0"))
        session.add_all([self.group, self.other_group, self.subject])
        self.teacher = self.add_teacher("t1@example.edu", "Iryna Melnyk")
        self.other_teacher = self.add_teacher("t2@example.edu", "Oleh Kovalenko")
        session.flush()
        self.slots = SqlAlchemyRepository(session, ScheduleSlot)
        self.service = ScheduleService(
            self.slots,
            SqlAlchemyRepository(session, Group),
            SqlAlchemyRepository(session, Subject),
            SqlAlchemyRepository(session, Teacher),
        )

    def add_teacher(self, email: str, name: str) -> Teacher:
        user = make_user(self.session, email, UserRole.TEACHER)
        teacher = Teacher(user=user, full_name=name, position="Dr", department="D")
        self.session.add(teacher)
        return teacher

    def data(self, **overrides: Any) -> ScheduleSlotIn:
        """A slot on Monday, first pair; override what the test is about."""
        fields = {
            "group_id": self.group.id,
            "subject_id": self.subject.id,
            "teacher_id": self.teacher.id,
            "room": "101",
            "day_of_week": 1,
            "pair_number": 1,
        }
        return ScheduleSlotIn(**(fields | overrides))

    def elsewhere(self, **overrides: Any) -> ScheduleSlotIn:
        """Another group, teacher and room: clashes only where overridden to."""
        other = {
            "group_id": self.other_group.id,
            "teacher_id": self.other_teacher.id,
            "room": "202",
        }
        return self.data(**(other | overrides))


@pytest.fixture
def world(db_session: Session) -> World:
    world = World(db_session)
    world.service.add_slot(world.data())  # the slot every test can clash with
    return world


def test_add_slot_stores_every_field(world: World) -> None:
    slot = world.service.add_slot(world.data(day_of_week=3, pair_number=4, room="305"))

    assert slot.id is not None
    assert slot.group is world.group
    assert slot.subject is world.subject
    assert slot.teacher is world.teacher
    assert (slot.room, slot.day_of_week, slot.pair_number) == ("305", 3, 4)


def test_group_cannot_have_two_classes_at_once(world: World) -> None:
    with pytest.raises(ConflictError, match="Group 'KN-21' already has a class on Monday, pair 1"):
        world.service.add_slot(world.elsewhere(group_id=world.group.id))


def test_teacher_cannot_be_in_two_classes_at_once(world: World) -> None:
    with pytest.raises(ConflictError, match="Iryna Melnyk already teaches on Monday, pair 1"):
        world.service.add_slot(world.elsewhere(teacher_id=world.teacher.id))


def test_room_cannot_hold_two_classes_at_once(world: World) -> None:
    with pytest.raises(ConflictError, match="Room 101 is already taken"):
        world.service.add_slot(world.elsewhere(room="101"))


def test_rejected_slot_is_not_stored(world: World) -> None:
    with pytest.raises(ConflictError):
        world.service.add_slot(world.elsewhere(room="101"))

    assert world.slots.count() == 1


def test_room_check_ignores_case_and_spaces(world: World) -> None:
    world.service.add_slot(world.data(room="a-12", pair_number=2))

    with pytest.raises(ConflictError, match="Room A-12"):
        world.service.add_slot(world.elsewhere(room="  A-12 ", pair_number=2))


def test_other_group_teacher_and_room_can_use_the_same_time(world: World) -> None:
    world.service.add_slot(world.elsewhere())

    assert world.slots.count() == 2


@pytest.mark.parametrize("when", [{"pair_number": 2}, {"day_of_week": 2}])
def test_same_group_teacher_and_room_are_free_at_another_time(
    world: World, when: dict[str, int]
) -> None:
    world.service.add_slot(world.data(**when))

    assert world.slots.count() == 2


@pytest.mark.parametrize("field", ["group_id", "subject_id", "teacher_id"])
def test_unknown_id_is_not_found(world: World, field: str) -> None:
    with pytest.raises(NotFoundError):
        world.service.add_slot(world.data(pair_number=2, **{field: 999_999}))


@pytest.mark.parametrize(
    "overrides",
    [
        {"day_of_week": 0},
        {"day_of_week": 7},
        {"pair_number": 0},
        {"pair_number": 9},
        {"room": "   "},
        {"room": "x" * 21},
    ],
)
def test_slot_data_is_validated(world: World, overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        world.data(**overrides)


def test_deactivated_teacher_gets_no_new_class(world: World) -> None:
    world.teacher.user.is_active = False

    with pytest.raises(ConflictError, match="deactivated"):
        world.service.add_slot(world.data())


def test_class_of_a_deactivated_teacher_can_still_be_moved(world: World) -> None:
    slot = world.slots.list()[0]  # the fixture's slot, taught by world.teacher
    world.teacher.user.is_active = False

    moved = world.service.update_slot(slot.id, world.data(pair_number=2))

    assert moved.pair_number == 2


def test_class_cannot_be_given_to_a_deactivated_teacher(world: World) -> None:
    slot = world.slots.list()[0]  # the fixture's slot, taught by world.teacher
    world.other_teacher.user.is_active = False

    with pytest.raises(ConflictError, match="deactivated"):
        world.service.update_slot(slot.id, world.data(teacher_id=world.other_teacher.id))
