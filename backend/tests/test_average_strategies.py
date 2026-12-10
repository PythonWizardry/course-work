"""Unit tests for the Strategy pattern: the three average formulas. No database needed."""

from decimal import Decimal

import pytest

from app.domain.average_strategies import (
    AverageStrategyName,
    CreditWeightedAverageStrategy,
    IAverageStrategy,
    SemesterAverageStrategy,
    SimpleAverageStrategy,
    create_average_strategy,
)
from app.models import Grade, Subject


def grade(score: int | None, credits: str = "5.0", semester: int = 1) -> Grade:
    subject = Subject(name="any", ects_credits=Decimal(credits))
    return Grade(score=score, semester=semester, subject=subject)


# Scores 90 / 70 / 50 with credits 4.5 / 3.0 / 1.5:
#   simple   = 210 / 3          = 70.00
#   weighted = 690 / 9          = 76.67 (76.666... rounded)
SAMPLE = [grade(90, "4.5"), grade(70, "3.0"), grade(50, "1.5")]


def test_simple_average() -> None:
    assert SimpleAverageStrategy().calculate(SAMPLE) == Decimal("70.00")


def test_credit_weighted_average() -> None:
    assert CreditWeightedAverageStrategy().calculate(SAMPLE) == Decimal("76.67")


def test_rounds_half_up_to_two_places() -> None:
    # (85 + 86 + 86) / 3 = 85.666...  and  (1 + 2) / 2 = 1.5 -> still 2 places
    assert SimpleAverageStrategy().calculate([grade(85), grade(86), grade(86)]) == Decimal("85.67")
    assert SimpleAverageStrategy().calculate([grade(1), grade(2)]) == Decimal("1.50")


def test_semester_average_of_chosen_semester() -> None:
    grades = [grade(80, semester=1), grade(60, semester=1), grade(90, semester=2)]

    assert SemesterAverageStrategy(semester=1).calculate(grades) == Decimal("70.00")
    assert SemesterAverageStrategy(semester=2).calculate(grades) == Decimal("90.00")


def test_semester_average_defaults_to_latest_semester() -> None:
    grades = [grade(80, semester=1), grade(60, semester=2), grade(100, semester=2)]

    assert SemesterAverageStrategy().calculate(grades) == Decimal("80.00")


def test_semester_without_grades_gives_none() -> None:
    assert SemesterAverageStrategy(semester=5).calculate([grade(80, semester=1)]) is None


@pytest.mark.parametrize(
    "strategy",
    [SimpleAverageStrategy(), CreditWeightedAverageStrategy(), SemesterAverageStrategy()],
)
def test_no_grades_gives_none(strategy: IAverageStrategy) -> None:
    assert strategy.calculate([]) is None


@pytest.mark.parametrize(
    "strategy",
    [SimpleAverageStrategy(), CreditWeightedAverageStrategy(), SemesterAverageStrategy()],
)
def test_grades_without_score_are_ignored(strategy: IAverageStrategy) -> None:
    assert strategy.calculate([grade(None), grade(None)]) is None
    assert strategy.calculate([grade(None), grade(80)]) == Decimal("80.00")


def test_failed_scores_still_count() -> None:
    # A debt keeps its (failing) score, so it pulls the average down.
    assert SimpleAverageStrategy().calculate([grade(90), grade(30)]) == Decimal("60.00")


def test_zero_total_credits_gives_none() -> None:
    assert CreditWeightedAverageStrategy().calculate([grade(80, "0.0")]) is None


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (AverageStrategyName.SIMPLE, SimpleAverageStrategy),
        (AverageStrategyName.CREDIT_WEIGHTED, CreditWeightedAverageStrategy),
        (AverageStrategyName.SEMESTER, SemesterAverageStrategy),
    ],
)
def test_factory_maps_every_name(name: AverageStrategyName, expected: type) -> None:
    assert isinstance(create_average_strategy(name), expected)
