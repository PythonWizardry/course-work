"""Stored averages must follow the formula and the credits, not only new grades."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.test_gradebook_facade import World


@pytest.fixture
def world(db_session: Session) -> World:
    """S0 has 90 in Databases (5 credits) and 60 in Algebra (1 credit); S1 has no grades."""
    world = World(db_session)
    for subject, score in ((world.subject, 90), (world.light_subject, 60)):
        grade = world.row_of(world.open(subject=subject), world.students[0])
        world.facade.record_grade(grade.id, world.teacher.id, score)
    return world


def averages(world: World) -> list[Decimal | None]:
    world.session.flush()
    for student in world.students[:2]:
        world.session.refresh(student)  # read what is really stored
    return [student.average_grade for student in world.students[:2]]


def test_changing_the_strategy_recalculates_the_averages(
    client: TestClient, admin_headers, world: World
):
    assert averages(world) == [Decimal("85.00"), None]  # weighted by credits

    response = client.put(
        "/api/v1/settings",
        json={"pass_threshold": 60, "average_strategy": "simple"},
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    assert averages(world) == [Decimal("75.00"), None]


def test_changing_credits_recalculates_the_averages(
    client: TestClient, admin_headers, world: World
):
    response = client.put(
        f"/api/v1/subjects/{world.light_subject.id}",
        json={"name": "Algebra", "ects_credits": 5.0},
        headers=admin_headers,
    )

    assert response.status_code == 200, response.text
    assert averages(world) == [Decimal("75.00"), None]
