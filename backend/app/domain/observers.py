"""Observer pattern: the observer interface and the two observers of a recorded grade."""

from abc import ABC, abstractmethod

from app.domain.average_strategies import IAverageStrategy
from app.domain.events import GradeRecorded
from app.models import Grade, Student
from app.repositories import IRepository


class IGradeObserver(ABC):
    """Observer: reacts to a recorded grade."""

    @abstractmethod
    def update(self, event: GradeRecorded) -> None: ...


class AverageRecalcObserver(IGradeObserver):
    """Concrete Observer: recalculates `students.average_grade` with the chosen strategy."""

    def __init__(
        self,
        students: IRepository[Student],
        grades: IRepository[Grade],
        strategy: IAverageStrategy,
    ) -> None:
        self.students = students
        self.grades = grades
        self.strategy = strategy

    def update(self, event: GradeRecorded) -> None:
        student = self.students.get(event.student_id)
        if student is None:  # cannot happen: a grade has a foreign key to its student
            return
        student.average_grade = self.strategy.calculate(self.grades.list(student_id=student.id))


class DebtCounterObserver(IGradeObserver):
    """Concrete Observer: recounts `students.debts_count`.

    Counts from the grades each time (not +1 / -1), so it stays correct after retakes.
    """

    def __init__(self, students: IRepository[Student], grades: IRepository[Grade]) -> None:
        self.students = students
        self.grades = grades

    def update(self, event: GradeRecorded) -> None:
        student = self.students.get(event.student_id)
        if student is None:  # cannot happen: a grade has a foreign key to its student
            return
        student.debts_count = sum(g.is_debt() for g in self.grades.list(student_id=student.id))
