"""Observer pattern: the event and the subject (publisher). Observers are in observers.py."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.observers import IGradeObserver


@dataclass(frozen=True)
class GradeRecorded:
    """Event: a score was recorded for a student's subject."""

    student_id: int
    subject_id: int
    score: int


class GradeEventPublisher:
    """Observer pattern, Subject: tells every subscribed observer about a recorded grade.

    Observers run in the caller's transaction. If one raises, the error propagates
    and the whole request rolls back, so the grade and its side effects stay consistent.
    """

    def __init__(self) -> None:
        self._observers: list[IGradeObserver] = []

    def subscribe(self, observer: "IGradeObserver") -> None:
        self._observers.append(observer)

    def notify(self, event: GradeRecorded) -> None:
        for observer in self._observers:
            observer.update(event)
