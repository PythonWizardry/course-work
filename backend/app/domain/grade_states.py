"""State pattern: the lifecycle of a grade (not graded -> passed / debt -> commission)."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

from app.models.enums import GradeStatus

if TYPE_CHECKING:
    from app.models.grade import Grade


class GradeAlreadyPassedError(Exception):
    """A passed grade cannot be recorded again."""


class GradeState(ABC):
    """State: what recording a score does, and whether the grade counts as a debt."""

    status: ClassVar[GradeStatus]

    @abstractmethod
    def record(self, ctx: "Grade", score: int, threshold: int) -> None:
        """Store the score on `ctx` and move it to the next status."""

    @abstractmethod
    def is_debt(self) -> bool: ...


def _apply(ctx: "Grade", score: int, attempt: int, threshold: int, on_fail: GradeStatus) -> None:
    ctx.score = score
    ctx.attempt = attempt
    ctx.status = GradeStatus.PASSED if score >= threshold else on_fail


class NotGradedState(GradeState):
    """Concrete State: first grading. Passed, or a debt if the score is too low."""

    status = GradeStatus.NOT_GRADED

    def record(self, ctx: "Grade", score: int, threshold: int) -> None:
        _apply(ctx, score, 1, threshold, on_fail=GradeStatus.DEBT)

    def is_debt(self) -> bool:
        return False


class PassedState(GradeState):
    """Concrete State: final. Recording again is an error."""

    status = GradeStatus.PASSED

    def record(self, ctx: "Grade", score: int, threshold: int) -> None:
        raise GradeAlreadyPassedError("Grade is already passed and cannot be changed")

    def is_debt(self) -> bool:
        return False


class DebtState(GradeState):
    """Concrete State: failed once. A retake with the teacher passes or goes to commission."""

    status = GradeStatus.DEBT

    def record(self, ctx: "Grade", score: int, threshold: int) -> None:
        _apply(ctx, score, 2, threshold, on_fail=GradeStatus.COMMISSION)

    def is_debt(self) -> bool:
        return True


class CommissionState(GradeState):
    """Concrete State: retake before a commission. Still a debt until passed."""

    status = GradeStatus.COMMISSION

    def record(self, ctx: "Grade", score: int, threshold: int) -> None:
        _apply(ctx, score, 3, threshold, on_fail=GradeStatus.COMMISSION)

    def is_debt(self) -> bool:
        return True


# The states hold no data, so one shared instance per status is enough.
_STATES: dict[GradeStatus, GradeState] = {
    state.status: state
    for state in (NotGradedState(), PassedState(), DebtState(), CommissionState())
}


def state_for(status: GradeStatus) -> GradeState:
    return _STATES[status]
