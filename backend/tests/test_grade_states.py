"""Unit tests for the State pattern: every transition of a grade. No database needed."""

import pytest

from app.domain.grade_states import (
    CommissionState,
    DebtState,
    GradeAlreadyPassedError,
    NotGradedState,
    PassedState,
)
from app.models import Grade, GradeStatus

THRESHOLD = 60


def make_grade(status: GradeStatus = GradeStatus.NOT_GRADED, attempt: int = 1) -> Grade:
    return Grade(status=status, attempt=attempt)


def test_new_grade_without_status_is_not_graded() -> None:
    grade = Grade()

    assert isinstance(grade.state, NotGradedState)
    assert grade.is_debt() is False


@pytest.mark.parametrize(
    ("status", "state_class"),
    [
        (GradeStatus.NOT_GRADED, NotGradedState),
        (GradeStatus.PASSED, PassedState),
        (GradeStatus.DEBT, DebtState),
        (GradeStatus.COMMISSION, CommissionState),
    ],
)
def test_state_matches_status(status: GradeStatus, state_class: type) -> None:
    assert isinstance(make_grade(status).state, state_class)


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (GradeStatus.NOT_GRADED, False),
        (GradeStatus.PASSED, False),
        (GradeStatus.DEBT, True),
        (GradeStatus.COMMISSION, True),
    ],
)
def test_is_debt(status: GradeStatus, expected: bool) -> None:
    assert make_grade(status).is_debt() is expected


@pytest.mark.parametrize("score", [60, 75, 100])
def test_not_graded_passes_at_or_above_threshold(score: int) -> None:
    grade = make_grade()

    grade.record(score, THRESHOLD)

    assert grade.status == GradeStatus.PASSED
    assert grade.score == score
    assert grade.attempt == 1


@pytest.mark.parametrize("score", [0, 35, 59])
def test_not_graded_becomes_debt_below_threshold(score: int) -> None:
    grade = make_grade()

    grade.record(score, THRESHOLD)

    assert grade.status == GradeStatus.DEBT
    assert grade.score == score
    assert grade.attempt == 1
    assert grade.is_debt() is True


def test_debt_retake_passes() -> None:
    grade = make_grade(GradeStatus.DEBT)

    grade.record(70, THRESHOLD)

    assert grade.status == GradeStatus.PASSED
    assert grade.score == 70
    assert grade.attempt == 2
    assert grade.is_debt() is False


def test_debt_retake_failed_goes_to_commission() -> None:
    grade = make_grade(GradeStatus.DEBT)

    grade.record(40, THRESHOLD)

    assert grade.status == GradeStatus.COMMISSION
    assert grade.attempt == 2
    assert grade.is_debt() is True


def test_commission_passes() -> None:
    grade = make_grade(GradeStatus.COMMISSION, attempt=2)

    grade.record(61, THRESHOLD)

    assert grade.status == GradeStatus.PASSED
    assert grade.attempt == 3


def test_commission_failed_stays_commission() -> None:
    grade = make_grade(GradeStatus.COMMISSION, attempt=2)

    grade.record(10, THRESHOLD)

    assert grade.status == GradeStatus.COMMISSION
    assert grade.score == 10
    assert grade.attempt == 3
    assert grade.is_debt() is True


def test_passed_cannot_be_recorded_again() -> None:
    grade = make_grade(GradeStatus.PASSED)
    grade.score = 80

    with pytest.raises(GradeAlreadyPassedError):
        grade.record(90, THRESHOLD)

    assert grade.score == 80
    assert grade.status == GradeStatus.PASSED


def test_threshold_comes_from_the_caller() -> None:
    low = make_grade()
    high = make_grade()

    low.record(50, 50)
    high.record(50, 51)

    assert low.status == GradeStatus.PASSED
    assert high.status == GradeStatus.DEBT
