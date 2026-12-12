"""Tests for GradebookFacade: opening a gradebook, recording / retaking, summary, gradebook."""

from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.facades.gradebook import GradebookFacade, create_gradebook_facade
from app.models import (
    AssessmentType,
    Grade,
    GradeStatus,
    Group,
    Student,
    Subject,
    SystemSetting,
    Teacher,
    UserRole,
)
from app.services.exceptions import ConflictError, ForbiddenError, NotFoundError
from tests.conftest import make_user

EXAM = AssessmentType.EXAM


class World:
    """A group of 3 students, another group with 1 student, 2 subjects and 2 teachers."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.group = self.add_group("KN-21")
        self.other_group = self.add_group("KN-22")
        self.students = [self.add_student(self.group, n) for n in range(3)]
        self.other_student = self.add_student(self.other_group, 9)
        self.subject = self.add_subject("Databases", "5.0")
        self.light_subject = self.add_subject("Algebra", "1.0")
        self.teacher = self.add_teacher("t1")
        self.other_teacher = self.add_teacher("t2")
        self.facade = create_gradebook_facade(session)

    def add_group(self, name: str) -> Group:
        group = Group(name=name, faculty="ICSIT", specialty="CS", year_of_study=2)
        self.session.add(group)
        self.session.flush()
        return group

    def add_student(self, group: Group, n: int) -> Student:
        user = make_user(self.session, f"s{n}@example.edu", UserRole.STUDENT)
        student = Student(user=user, full_name=f"S{n}", record_book_no=f"RB-{n}", group=group)
        self.session.add(student)
        self.session.flush()
        return student

    def add_subject(self, name: str, credits: str) -> Subject:
        subject = Subject(name=name, ects_credits=Decimal(credits))
        self.session.add(subject)
        self.session.flush()
        return subject

    def add_teacher(self, login: str) -> Teacher:
        user = make_user(self.session, f"{login}@example.edu", UserRole.TEACHER)
        teacher = Teacher(user=user, full_name=login, position="Dr", department="D")
        self.session.add(teacher)
        self.session.flush()
        return teacher

    def open(self, semester: int = 3, subject: Subject | None = None) -> list[Grade]:
        return self.facade.open_gradebook(
            self.group.id, (subject or self.subject).id, self.teacher.id, semester, EXAM
        )

    def row_of(self, sheet: list[Grade], student: Student) -> Grade:
        return next(g for g in sheet if g.student_id == student.id)


@pytest.fixture
def world(db_session: Session) -> World:
    return World(db_session)


# --- open_gradebook ---


def test_open_gradebook_creates_a_not_graded_row_per_student(world: World) -> None:
    sheet = world.open(semester=3)

    assert {g.student_id for g in sheet} == {s.id for s in world.students}
    for grade in sheet:
        assert grade.status == GradeStatus.NOT_GRADED
        assert grade.score is None
        assert grade.attempt == 1
        assert grade.subject_id == world.subject.id
        assert grade.teacher_id == world.teacher.id
        assert grade.semester == 3
        assert grade.type == EXAM


def test_open_gradebook_is_idempotent(world: World) -> None:
    first = world.open()
    second = world.open()

    assert [g.id for g in second] == [g.id for g in first]
    assert len(world.facade.grades.list()) == 3


def test_open_gradebook_adds_only_missing_rows_and_keeps_existing_ones(world: World) -> None:
    sheet = world.open()
    graded = world.row_of(sheet, world.students[0])
    world.facade.record_grade(graded.id, world.teacher.id, 90)
    newcomer = world.add_student(world.group, 7)

    again = world.facade.open_gradebook(
        world.group.id, world.subject.id, world.other_teacher.id, 3, AssessmentType.CREDIT
    )

    assert len(again) == 4
    assert graded.status == GradeStatus.PASSED  # not reset
    assert graded.teacher_id == world.teacher.id  # not overwritten
    new_row = world.row_of(again, newcomer)
    assert new_row.teacher_id == world.other_teacher.id
    assert new_row.type == AssessmentType.CREDIT


def test_reopening_with_another_teacher_moves_only_ungraded_rows(world: World) -> None:
    sheet = world.open()
    passed, debt, ungraded = (world.row_of(sheet, s) for s in world.students)
    world.facade.record_grade(passed.id, world.teacher.id, 90)
    world.facade.record_grade(debt.id, world.teacher.id, 40)

    world.facade.open_gradebook(world.group.id, world.subject.id, world.other_teacher.id, 3, EXAM)

    assert passed.teacher_id == world.teacher.id
    assert debt.teacher_id == world.teacher.id
    assert ungraded.teacher_id == world.other_teacher.id
    # The right to record moves with the row.
    with pytest.raises(ForbiddenError):
        world.facade.record_grade(ungraded.id, world.teacher.id, 80)
    world.facade.record_grade(ungraded.id, world.other_teacher.id, 80)
    assert ungraded.status == GradeStatus.PASSED


def test_reopening_with_another_type_changes_only_ungraded_rows(world: World) -> None:
    sheet = world.open()
    graded, ungraded, _ = (world.row_of(sheet, s) for s in world.students)
    world.facade.record_grade(graded.id, world.teacher.id, 90)

    world.facade.open_gradebook(
        world.group.id, world.subject.id, world.teacher.id, 3, AssessmentType.CREDIT
    )

    assert graded.type == EXAM
    assert ungraded.type == AssessmentType.CREDIT


def test_open_gradebook_for_another_semester_makes_new_rows(world: World) -> None:
    world.open(semester=3)
    world.open(semester=4)

    assert len(world.facade.grades.list()) == 6


def test_open_gradebook_of_an_empty_group_gives_nothing(world: World) -> None:
    empty = world.add_group("EMPTY")

    sheet = world.facade.open_gradebook(empty.id, world.subject.id, world.teacher.id, 1, EXAM)

    assert sheet == []


@pytest.mark.parametrize("missing", ["group", "subject", "teacher"])
def test_open_gradebook_unknown_ids_give_not_found(world: World, missing: str) -> None:
    ids = {"group": world.group.id, "subject": world.subject.id, "teacher": world.teacher.id}
    ids[missing] = 999_999

    with pytest.raises(NotFoundError):
        world.facade.open_gradebook(ids["group"], ids["subject"], ids["teacher"], 1, EXAM)


# --- record_grade ---


def test_record_passing_score_updates_grade_and_student(world: World) -> None:
    sheet = world.open()
    student = world.students[0]

    grade = world.facade.record_grade(world.row_of(sheet, student).id, world.teacher.id, 85)

    assert grade.status == GradeStatus.PASSED
    assert grade.score == 85
    assert grade.attempt == 1
    assert student.average_grade == Decimal("85.00")
    assert student.debts_count == 0


def test_record_failing_score_makes_a_debt(world: World) -> None:
    sheet = world.open()
    student = world.students[0]

    grade = world.facade.record_grade(world.row_of(sheet, student).id, world.teacher.id, 40)

    assert grade.status == GradeStatus.DEBT
    assert student.debts_count == 1
    assert student.average_grade == Decimal("40.00")


def test_retake_that_passes_clears_the_debt(world: World) -> None:
    grade_id = world.row_of(world.open(), world.students[0]).id
    student = world.students[0]
    world.facade.record_grade(grade_id, world.teacher.id, 40)

    grade = world.facade.record_grade(grade_id, world.teacher.id, 70)

    assert grade.status == GradeStatus.PASSED
    assert grade.attempt == 2
    assert student.debts_count == 0
    assert student.average_grade == Decimal("70.00")


def test_failed_retake_goes_to_commission_and_stays_a_debt(world: World) -> None:
    grade_id = world.row_of(world.open(), world.students[0]).id
    world.facade.record_grade(grade_id, world.teacher.id, 40)

    grade = world.facade.record_grade(grade_id, world.teacher.id, 30)

    assert grade.status == GradeStatus.COMMISSION
    assert world.students[0].debts_count == 1


def test_only_the_assigned_teacher_can_record(world: World) -> None:
    grade = world.row_of(world.open(), world.students[0])

    with pytest.raises(ForbiddenError):
        world.facade.record_grade(grade.id, world.other_teacher.id, 80)

    assert grade.status == GradeStatus.NOT_GRADED
    assert grade.score is None
    assert world.students[0].average_grade is None  # no observer ran


def test_another_teacher_cannot_retake_and_the_teacher_never_changes(world: World) -> None:
    grade_id = world.row_of(world.open(), world.students[0]).id
    grade = world.facade.record_grade(grade_id, world.teacher.id, 40)

    with pytest.raises(ForbiddenError):
        world.facade.record_grade(grade_id, world.other_teacher.id, 70)

    assert grade.status == GradeStatus.DEBT
    assert grade.teacher_id == world.teacher.id
    world.facade.record_grade(grade_id, world.teacher.id, 70)  # the assigned one still can
    assert grade.teacher_id == world.teacher.id


def test_record_on_a_passed_grade_is_a_conflict_and_changes_nothing(world: World) -> None:
    grade_id = world.row_of(world.open(), world.students[0]).id
    grade = world.facade.record_grade(grade_id, world.teacher.id, 80)

    with pytest.raises(ConflictError):
        world.facade.record_grade(grade_id, world.teacher.id, 100)

    assert grade.score == 80


def test_record_unknown_grade_is_not_found(world: World) -> None:
    with pytest.raises(NotFoundError):
        world.facade.record_grade(999_999, world.teacher.id, 80)


def test_pass_threshold_comes_from_the_settings(world: World, db_session: Session) -> None:
    db_session.add(SystemSetting(key="pass_threshold", value="80", description="d"))
    db_session.flush()
    grade_id = world.row_of(world.open(), world.students[0]).id

    grade = world.facade.record_grade(grade_id, world.teacher.id, 75)

    assert grade.status == GradeStatus.DEBT


def test_average_formula_comes_from_the_settings(world: World, db_session: Session) -> None:
    # 100 in a 5-credit subject and 50 in a 1-credit one: simple 75.00, weighted 91.67.
    sheet = world.open()
    light = world.open(subject=world.light_subject)
    student = world.students[0]

    def record_both(facade: GradebookFacade) -> None:
        facade.record_grade(world.row_of(sheet, student).id, world.teacher.id, 100)
        facade.record_grade(world.row_of(light, student).id, world.teacher.id, 50)

    record_both(world.facade)
    assert student.average_grade == Decimal("91.67")  # default: credit_weighted

    db_session.add(SystemSetting(key="average_strategy", value="simple", description="d"))
    db_session.flush()
    world.facade = create_gradebook_facade(db_session)  # strategy is read when the facade is built
    other = world.students[1]
    world.facade.record_grade(world.row_of(sheet, other).id, world.teacher.id, 100)
    world.facade.record_grade(world.row_of(light, other).id, world.teacher.id, 50)
    assert other.average_grade == Decimal("75.00")


# --- get_student_summary ---


def test_student_summary_lists_grades_and_debts(world: World) -> None:
    sheet = world.open(semester=3)
    light = world.open(semester=3, subject=world.light_subject)
    student = world.students[0]
    world.facade.record_grade(world.row_of(sheet, student).id, world.teacher.id, 90)
    world.facade.record_grade(world.row_of(light, student).id, world.teacher.id, 20)

    summary = world.facade.get_student_summary(student.id)

    assert summary.student is student
    assert len(summary.grades) == 2
    assert [g.subject_id for g in summary.debts] == [world.light_subject.id]
    assert summary.student.debts_count == 1


def test_student_summary_of_a_student_without_grades(world: World) -> None:
    summary = world.facade.get_student_summary(world.students[0].id)

    assert summary.grades == []
    assert summary.debts == []
    assert summary.student.average_grade is None


def test_student_summary_unknown_student_is_not_found(world: World) -> None:
    with pytest.raises(NotFoundError):
        world.facade.get_student_summary(999_999)


# --- get_group_gradebook ---


def test_group_gradebook_has_only_that_group_and_subject(world: World) -> None:
    world.open(semester=3)
    world.open(semester=3, subject=world.light_subject)
    world.facade.open_gradebook(world.other_group.id, world.subject.id, world.teacher.id, 3, EXAM)

    book = world.facade.get_group_gradebook(world.group.id, world.subject.id)

    assert len(book) == 3
    assert {g.student_id for g in book} == {s.id for s in world.students}
    assert {g.subject_id for g in book} == {world.subject.id}


def test_group_gradebook_before_it_is_opened_is_empty(world: World) -> None:
    assert world.facade.get_group_gradebook(world.group.id, world.subject.id) == []


def test_group_gradebook_unknown_ids_give_not_found(world: World) -> None:
    with pytest.raises(NotFoundError):
        world.facade.get_group_gradebook(999_999, world.subject.id)
    with pytest.raises(NotFoundError):
        world.facade.get_group_gradebook(world.group.id, 999_999)


def test_open_gradebook_for_a_deactivated_teacher_is_a_conflict(world: World) -> None:
    world.other_teacher.user.is_active = False

    with pytest.raises(ConflictError, match="deactivated"):
        world.facade.open_gradebook(
            world.group.id, world.subject.id, world.other_teacher.id, 3, EXAM
        )


def test_semester_must_fit_the_year_of_study(world: World) -> None:
    assert len(world.open(semester=4)) == 3  # year 2: semesters 1-4

    with pytest.raises(ConflictError, match="at most 4"):
        world.open(semester=5)
