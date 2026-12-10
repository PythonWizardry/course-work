"""Tests for the Observer pattern: the publisher (no DB) and the two observers (test DB)."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.domain.average_strategies import CreditWeightedAverageStrategy, SimpleAverageStrategy
from app.domain.events import GradeEventPublisher, GradeRecorded
from app.domain.observers import AverageRecalcObserver, DebtCounterObserver, IGradeObserver
from app.models import (
    AssessmentType,
    Grade,
    GradeStatus,
    Group,
    Student,
    Subject,
    Teacher,
    UserRole,
)
from app.repositories import SqlAlchemyRepository
from tests.conftest import make_user

EVENT = GradeRecorded(student_id=1, subject_id=2, score=75)


# --- GradeEventPublisher (pure unit tests, fake observers) ---


class SpyObserver(IGradeObserver):
    def __init__(self, calls: list[str], name: str) -> None:
        self.calls = calls
        self.name = name
        self.events: list[GradeRecorded] = []

    def update(self, event: GradeRecorded) -> None:
        self.events.append(event)
        self.calls.append(self.name)


def test_publisher_notifies_every_subscriber_in_order() -> None:
    calls: list[str] = []
    first, second = SpyObserver(calls, "first"), SpyObserver(calls, "second")
    publisher = GradeEventPublisher()
    publisher.subscribe(first)
    publisher.subscribe(second)

    publisher.notify(EVENT)

    assert calls == ["first", "second"]
    assert first.events == [EVENT]
    assert second.events == [EVENT]


def test_publisher_without_subscribers_does_nothing() -> None:
    GradeEventPublisher().notify(EVENT)


def test_publisher_notifies_on_every_event() -> None:
    spy = SpyObserver([], "spy")
    publisher = GradeEventPublisher()
    publisher.subscribe(spy)
    other = GradeRecorded(student_id=3, subject_id=4, score=10)

    publisher.notify(EVENT)
    publisher.notify(other)

    assert spy.events == [EVENT, other]


# --- Observers (need the database) ---


class Fixture:
    """A student with a teacher, helper methods to add grades, and the repositories."""

    def __init__(self, session: Session) -> None:
        group = Group(name="KN-21", faculty="ICSIT", specialty="CS", year_of_study=2)
        user = make_user(session, "student@example.edu", UserRole.STUDENT)
        teacher_user = make_user(session, "teacher@example.edu", UserRole.TEACHER)
        self.student = Student(user=user, full_name="Anna", record_book_no="RB-1", group=group)
        self.teacher = Teacher(user=teacher_user, full_name="T", position="Dr", department="D")
        session.add_all([group, self.student, self.teacher])
        session.flush()
        self.session = session
        self.students = SqlAlchemyRepository(session, Student)
        self.grades = SqlAlchemyRepository(session, Grade)

    def add_grade(
        self, score: int | None, status: GradeStatus, credits: str = "5.0", name: str = "S"
    ) -> Grade:
        subject = Subject(name=f"{name}{score}{status}", ects_credits=Decimal(credits))
        grade = Grade(
            student=self.student,
            subject=subject,
            teacher=self.teacher,
            type=AssessmentType.EXAM,
            semester=1,
            score=score,
            status=status,
        )
        self.session.add_all([subject, grade])
        self.session.flush()
        return grade

    def event(self) -> GradeRecorded:
        return GradeRecorded(student_id=self.student.id, subject_id=1, score=0)


def test_average_observer_writes_the_strategy_result(db_session: Session) -> None:
    fx = Fixture(db_session)
    fx.add_grade(90, GradeStatus.PASSED, credits="4.5")
    fx.add_grade(70, GradeStatus.PASSED, credits="3.0")
    fx.add_grade(50, GradeStatus.DEBT, credits="1.5")

    AverageRecalcObserver(fx.students, fx.grades, SimpleAverageStrategy()).update(fx.event())
    assert fx.student.average_grade == Decimal("70.00")

    AverageRecalcObserver(fx.students, fx.grades, CreditWeightedAverageStrategy()).update(
        fx.event()
    )
    assert fx.student.average_grade == Decimal("76.67")


def test_average_observer_follows_a_retake(db_session: Session) -> None:
    fx = Fixture(db_session)
    grade = fx.add_grade(40, GradeStatus.DEBT)
    observer = AverageRecalcObserver(fx.students, fx.grades, SimpleAverageStrategy())
    observer.update(fx.event())
    assert fx.student.average_grade == Decimal("40.00")

    grade.record(80, 60)  # the retake updates the same row
    observer.update(fx.event())

    assert fx.student.average_grade == Decimal("80.00")


def test_average_observer_sets_none_without_scores(db_session: Session) -> None:
    fx = Fixture(db_session)
    fx.student.average_grade = Decimal("50.00")
    fx.add_grade(None, GradeStatus.NOT_GRADED)

    AverageRecalcObserver(fx.students, fx.grades, SimpleAverageStrategy()).update(fx.event())

    assert fx.student.average_grade is None


def test_average_observer_ignores_other_students(db_session: Session) -> None:
    fx = Fixture(db_session)
    # A second student with a 100 that must not leak into the first student's average.
    other_user = make_user(db_session, "other@example.edu", UserRole.STUDENT)
    other_student = Student(
        user=other_user, full_name="Other", record_book_no="RB-2", group=fx.student.group
    )
    db_session.add(other_student)
    db_session.flush()
    subject = Subject(name="Other subject", ects_credits=Decimal("5.0"))
    db_session.add(subject)
    db_session.add(
        Grade(
            student=other_student,
            subject=subject,
            teacher=fx.teacher,
            type=AssessmentType.EXAM,
            semester=1,
            score=100,
            status=GradeStatus.PASSED,
        )
    )
    fx.add_grade(60, GradeStatus.PASSED)

    AverageRecalcObserver(fx.students, fx.grades, SimpleAverageStrategy()).update(fx.event())

    assert fx.student.average_grade == Decimal("60.00")


def test_debt_observer_counts_debt_and_commission_only(db_session: Session) -> None:
    fx = Fixture(db_session)
    fx.add_grade(90, GradeStatus.PASSED)
    fx.add_grade(None, GradeStatus.NOT_GRADED)
    fx.add_grade(40, GradeStatus.DEBT)
    fx.add_grade(30, GradeStatus.COMMISSION)

    DebtCounterObserver(fx.students, fx.grades).update(fx.event())

    assert fx.student.debts_count == 2


def test_debt_observer_goes_down_when_a_debt_is_passed(db_session: Session) -> None:
    fx = Fixture(db_session)
    grade = fx.add_grade(40, GradeStatus.DEBT)
    observer = DebtCounterObserver(fx.students, fx.grades)
    observer.update(fx.event())
    assert fx.student.debts_count == 1

    grade.record(75, 60)
    observer.update(fx.event())

    assert fx.student.debts_count == 0


def test_publisher_drives_both_observers(db_session: Session) -> None:
    fx = Fixture(db_session)
    fx.add_grade(80, GradeStatus.PASSED)
    fx.add_grade(20, GradeStatus.DEBT)
    publisher = GradeEventPublisher()
    publisher.subscribe(AverageRecalcObserver(fx.students, fx.grades, SimpleAverageStrategy()))
    publisher.subscribe(DebtCounterObserver(fx.students, fx.grades))

    publisher.notify(fx.event())

    assert fx.student.average_grade == Decimal("50.00")
    assert fx.student.debts_count == 1
