"""Facade pattern: one simple entry point for everything that happens in a gradebook."""

from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.domain.events import GradeEventPublisher, GradeRecorded
from app.domain.grade_states import GradeAlreadyPassedError
from app.domain.observers import AverageRecalcObserver, DebtCounterObserver
from app.models import (
    AssessmentType,
    Grade,
    GradeStatus,
    Group,
    Student,
    Subject,
    SystemSetting,
    Teacher,
)
from app.repositories import IRepository, SqlAlchemyRepository
from app.services.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.services.settings_service import SettingsService


@dataclass
class StudentSummary:
    """A student with all their grades and the ones that are academic debts.

    `average_grade` and `debts_count` are the denormalized values on `student`.
    """

    student: Student
    grades: list[Grade]
    debts: list[Grade]


def _require[T](repository: IRepository[T], entity: str, id: int) -> T:
    found = repository.get(id)
    if found is None:
        raise NotFoundError(entity, id)
    return found


class GradebookFacade:
    """Facade: hides repositories, settings, the Grade state machine and the observers."""

    def __init__(
        self,
        grades: IRepository[Grade],
        students: IRepository[Student],
        subjects: IRepository[Subject],
        groups: IRepository[Group],
        teachers: IRepository[Teacher],
        publisher: GradeEventPublisher,
        settings: SettingsService,
    ) -> None:
        self.grades = grades
        self.students = students
        self.subjects = subjects
        self.groups = groups
        self.teachers = teachers
        self.publisher = publisher
        self.settings = settings

    def open_gradebook(
        self,
        group_id: int,
        subject_id: int,
        teacher_id: int,
        semester: int,
        type: AssessmentType,
    ) -> list[Grade]:
        """Give every student of the group a NOT_GRADED row for the subject and semester.

        Repeating it adds no duplicates and never touches a graded row. Rows that are still
        NOT_GRADED take the new `teacher_id` and `type`, so a wrongly opened sheet can be fixed.
        """
        group = _require(self.groups, "Group", group_id)
        _require(self.subjects, "Subject", subject_id)
        teacher = _require(self.teachers, "Teacher", teacher_id)
        if not teacher.user.is_active:
            raise ConflictError(f"{teacher.full_name} is deactivated and can't get a gradebook")
        # Two semesters per year: a year-2 group can't be graded for semester 5.
        if semester > 2 * group.year_of_study:
            raise ConflictError(
                f"Group '{group.name}' is in year {group.year_of_study}, "
                f"so the semester can be at most {2 * group.year_of_study}"
            )
        student_ids = [s.id for s in self.students.list(group_id=group_id)]
        have_row = set()
        for grade in self.grades.list(
            subject_id=subject_id, semester=semester, student_id=student_ids
        ):
            have_row.add(grade.student_id)
            if grade.status == GradeStatus.NOT_GRADED:
                grade.teacher_id = teacher_id
                grade.type = type
        for student_id in student_ids:
            if student_id not in have_row:
                self.grades.add(
                    Grade(
                        student_id=student_id,
                        subject_id=subject_id,
                        teacher_id=teacher_id,
                        type=type,
                        semester=semester,
                        status=GradeStatus.NOT_GRADED,
                    )
                )
        return self.grades.list(subject_id=subject_id, semester=semester, student_id=student_ids)

    def record_grade(self, grade_id: int, teacher_id: int, score: int) -> Grade:
        """First grading or retake of an existing row; then the observers update the student.

        Only the teacher the gradebook was opened for may record in it.
        """
        grade = _require(self.grades, "Grade", grade_id)
        if grade.teacher_id != teacher_id:
            raise ForbiddenError("This grade is assigned to another teacher")
        try:
            grade.record(score, self.settings.pass_threshold())
        except GradeAlreadyPassedError as error:
            raise ConflictError(str(error)) from error
        self.publisher.notify(
            GradeRecorded(student_id=grade.student_id, subject_id=grade.subject_id, score=score)
        )
        return grade

    def get_student_summary(self, student_id: int) -> StudentSummary:
        student = _require(self.students, "Student", student_id)
        grades = self.grades.list(student_id=student_id)
        return StudentSummary(student, grades, [g for g in grades if g.is_debt()])

    def get_group_gradebook(self, group_id: int, subject_id: int) -> list[Grade]:
        """All grade rows (every semester) of the group's students for one subject."""
        _require(self.groups, "Group", group_id)
        _require(self.subjects, "Subject", subject_id)
        student_ids = [s.id for s in self.students.list(group_id=group_id)]
        return self.grades.list(subject_id=subject_id, student_id=student_ids)

    def get_teacher_grades(
        self, teacher_id: int, subject_id: int | None = None, semester: int | None = None
    ) -> list[Grade]:
        """Every grade row assigned to the teacher, whatever group its student is in now."""
        filters = {"subject_id": subject_id, "semester": semester}
        return self.grades.list(
            teacher_id=teacher_id, **{name: v for name, v in filters.items() if v is not None}
        )

    def recalculate_averages(self) -> None:
        """Recalculate every student's average with the current strategy and credits.

        Needed when the formula or a subject's credits change: no grade is recorded then,
        so the observers are not triggered.
        """
        strategy = self.settings.average_strategy()
        grades_by_student: defaultdict[int, list[Grade]] = defaultdict(list)
        for grade in self.grades.list():
            grades_by_student[grade.student_id].append(grade)
        for student in self.students.list():
            student.average_grade = strategy.calculate(grades_by_student[student.id])


def create_gradebook_facade(session: Session) -> GradebookFacade:
    """The one place that wires repositories, observers and the strategy from the settings."""
    settings = SettingsService(SqlAlchemyRepository(session, SystemSetting))
    students = SqlAlchemyRepository(session, Student)
    grades = SqlAlchemyRepository(session, Grade)
    publisher = GradeEventPublisher()
    publisher.subscribe(AverageRecalcObserver(students, grades, settings.average_strategy()))
    publisher.subscribe(DebtCounterObserver(students, grades))
    return GradebookFacade(
        grades=grades,
        students=students,
        subjects=SqlAlchemyRepository(session, Subject),
        groups=SqlAlchemyRepository(session, Group),
        teachers=SqlAlchemyRepository(session, Teacher),
        publisher=publisher,
        settings=settings,
    )
