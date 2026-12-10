"""The demo seed records grades through the facade, so the denormalized fields must be filled."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Grade, GradeStatus, Student, User
from app.seed import ADMIN_EMAIL, seed


def test_seed_fills_average_and_debts_through_the_facade(db_session: Session) -> None:
    seed(db_session)
    db_session.flush()

    students = list(db_session.scalars(select(Student)))
    assert len(students) == 40
    for student in students:
        grades = list(db_session.scalars(select(Grade).where(Grade.student_id == student.id)))
        assert student.debts_count == sum(g.is_debt() for g in grades)
        has_scores = any(g.score is not None for g in grades)
        assert (student.average_grade is not None) == has_scores


def test_seed_grades_follow_the_state_rules(db_session: Session) -> None:
    seed(db_session)
    db_session.flush()

    grades = list(db_session.scalars(select(Grade)))
    assert {g.status for g in grades} == set(GradeStatus)  # every state appears in the demo
    for grade in grades:
        if grade.status == GradeStatus.NOT_GRADED:
            assert grade.score is None
            assert grade.attempt == 1
        elif grade.status == GradeStatus.PASSED:
            assert grade.score is not None
            assert grade.score >= 60
        else:
            assert grade.score is not None
            assert grade.score < 60


def test_seed_creates_admin_and_one_row_per_enrollment(db_session: Session) -> None:
    seed(db_session)
    db_session.flush()

    assert db_session.scalar(select(User).where(User.email == ADMIN_EMAIL)) is not None
    distinct = db_session.scalar(
        select(func.count()).select_from(
            select(Grade.student_id, Grade.subject_id, Grade.semester).distinct().subquery()
        )
    )
    assert distinct == db_session.scalar(select(func.count()).select_from(Grade))
