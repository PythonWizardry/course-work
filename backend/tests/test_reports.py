"""The three concrete reports, on real grades recorded through the facade."""

import pytest
from sqlalchemy.orm import Session

from app.models import Grade
from app.reports import (
    AcademicDebtsReport,
    GroupPerformanceReport,
    Report,
    TeacherStatisticsReport,
)
from tests.test_gradebook_facade import World


@pytest.fixture
def world(db_session: Session) -> World:
    """KN-21: S0 passes, S1 has a debt, S2 is not graded. KN-22 (1 student) has no grades."""
    world = World(db_session)
    sheet = world.open()
    record(world, sheet, 0, 91)
    record(world, sheet, 1, 40)
    return world


def record(world: World, sheet: list[Grade], student: int, score: int) -> None:
    grade = world.row_of(sheet, world.students[student])
    world.facade.record_grade(grade.id, world.teacher.id, score)
    world.session.commit()  # as the request that records a grade does


def test_group_performance_has_one_row_per_group(world: World):
    result = GroupPerformanceReport(world.session).generate()

    assert result.rows == [
        {
            "group": "KN-21",
            "year_of_study": 2,
            "students": 3,
            "average_grade": 65.5,
            "students_with_debts": 1,
            "debts": 1,
        },
        {
            "group": "KN-22",
            "year_of_study": 2,
            "students": 1,
            "average_grade": None,
            "students_with_debts": 0,
            "debts": 0,
        },
    ]


def test_group_performance_shows_a_group_without_students(world: World):
    empty = world.add_group("KN-23")

    result = GroupPerformanceReport(world.session, {"group_id": empty.id}).generate()

    assert [(r["group"], r["students"], r["average_grade"]) for r in result.rows] == [
        ("KN-23", 0, None)
    ]


def test_group_performance_filters_by_year_of_study(world: World):
    world.add_group("KN-31").year_of_study = 3
    world.session.commit()

    result = GroupPerformanceReport(world.session, {"year_of_study": 3}).generate()

    assert [r["group"] for r in result.rows] == ["KN-31"]


def test_teacher_statistics_averages_the_scores_of_each_teacher(world: World):
    result = TeacherStatisticsReport(world.session).generate()

    assert result.rows == [
        {"teacher": "t1", "department": "D", "graded": 2, "average_score": 65.5},
        {"teacher": "t2", "department": "D", "graded": 0, "average_score": None},
    ]


def test_academic_debts_lists_debt_and_commission_rows(world: World):
    sheet = world.open(subject=world.light_subject)
    record(world, sheet, 0, 10)
    record(world, sheet, 0, 20)  # failed retake: goes to commission

    result = AcademicDebtsReport(world.session).generate()

    assert [(r["student"], r["subject"], r["score"], r["state"]) for r in result.rows] == [
        ("S0", "Algebra", 20, "COMMISSION"),
        ("S1", "Databases", 40, "DEBT"),
    ]


def test_academic_debts_filters_by_group(world: World):
    result = AcademicDebtsReport(world.session, {"group_id": world.other_group.id}).generate()

    assert result.rows == []


@pytest.mark.parametrize(
    "report_class", [GroupPerformanceReport, TeacherStatisticsReport, AcademicDebtsReport]
)
def test_every_row_has_exactly_the_report_columns(world: World, report_class: type[Report]):
    result = report_class(world.session).generate()

    assert result.rows
    assert all(list(row) == result.columns for row in result.rows)
