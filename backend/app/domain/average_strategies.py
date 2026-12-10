"""Strategy pattern: interchangeable formulas for a student's average grade."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.grade import Grade


class AverageStrategyName(StrEnum):
    """Value of the `average_strategy` system setting: which formula calculates the average."""

    SIMPLE = "simple"
    CREDIT_WEIGHTED = "credit_weighted"
    SEMESTER = "semester"


class IAverageStrategy(ABC):
    """Strategy: one way to turn a student's grades into a single average."""

    @abstractmethod
    def calculate(self, grades: list["Grade"]) -> Decimal | None:
        """The average rounded to 2 places, or None if no grade has a score."""


def _weighted_average(
    grades: list["Grade"], weight: Callable[["Grade"], Decimal]
) -> Decimal | None:
    # Grades without a score (not graded yet) take no part in the average.
    pairs = [(Decimal(g.score), weight(g)) for g in grades if g.score is not None]
    total_weight = sum((w for _, w in pairs), Decimal(0))
    if total_weight == 0:
        return None
    mean = sum((score * w for score, w in pairs), Decimal(0)) / total_weight
    return mean.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class SimpleAverageStrategy(IAverageStrategy):
    """Concrete Strategy: every grade counts equally."""

    def calculate(self, grades: list["Grade"]) -> Decimal | None:
        return _weighted_average(grades, lambda _: Decimal(1))


class CreditWeightedAverageStrategy(IAverageStrategy):
    """Concrete Strategy: each grade is weighted by the subject's ECTS credits."""

    def calculate(self, grades: list["Grade"]) -> Decimal | None:
        return _weighted_average(grades, lambda g: g.subject.ects_credits)


class SemesterAverageStrategy(IAverageStrategy):
    """Concrete Strategy: simple average of one semester (default: the latest with grades)."""

    def __init__(self, semester: int | None = None) -> None:
        self.semester = semester

    def calculate(self, grades: list["Grade"]) -> Decimal | None:
        semester = self.semester
        if semester is None:
            scored = [g.semester for g in grades if g.score is not None]
            if not scored:
                return None
            semester = max(scored)
        return SimpleAverageStrategy().calculate([g for g in grades if g.semester == semester])


# Adding a formula = a new class + one line here; no existing code changes (OCP).
_STRATEGIES: dict[AverageStrategyName, type[IAverageStrategy]] = {
    AverageStrategyName.SIMPLE: SimpleAverageStrategy,
    AverageStrategyName.CREDIT_WEIGHTED: CreditWeightedAverageStrategy,
    AverageStrategyName.SEMESTER: SemesterAverageStrategy,
}


def create_average_strategy(name: AverageStrategyName) -> IAverageStrategy:
    return _STRATEGIES[name]()
