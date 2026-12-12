from pydantic import BaseModel, Field

from app.models import AssessmentType, Grade, GradeStatus
from app.schemas.common import JsonDecimal


class GradebookOpen(BaseModel):
    """Body of POST /gradebooks: which sheet to open, and who will grade it."""

    group_id: int
    subject_id: int
    teacher_id: int
    semester: int = Field(ge=1, le=12)
    type: AssessmentType


class GradeRecord(BaseModel):
    """Body of PUT /grades/{id}. The teacher is the current user, never part of the body."""

    score: int = Field(ge=0, le=100)


class GradeRead(BaseModel):
    id: int
    student_id: int
    subject_id: int
    teacher_id: int
    type: AssessmentType
    semester: int
    score: int | None
    attempt: int
    status: GradeStatus
    is_debt: bool

    @classmethod
    def from_grade(cls, grade: Grade) -> "GradeRead":
        return cls(**cls._fields(grade))

    @staticmethod
    def _fields(grade: Grade) -> dict[str, object]:
        # Built by hand: `is_debt` is a method on Grade, so from_attributes can't read it.
        return dict(
            id=grade.id,
            student_id=grade.student_id,
            subject_id=grade.subject_id,
            teacher_id=grade.teacher_id,
            type=grade.type,
            semester=grade.semester,
            score=grade.score,
            attempt=grade.attempt,
            status=grade.status,
            is_debt=grade.is_debt(),
        )


class StudentGradeRead(GradeRead):
    """A grade as the student sees it: with the subject and teacher names."""

    subject_name: str
    ects_credits: JsonDecimal
    teacher_name: str

    @classmethod
    def from_grade(cls, grade: Grade) -> "StudentGradeRead":
        return cls(
            **cls._fields(grade),
            subject_name=grade.subject.name,
            ects_credits=grade.subject.ects_credits,
            teacher_name=grade.teacher.full_name,
        )


class StudentGradesRead(BaseModel):
    """GET /students/me/grades: the denormalized average and debt count, and every grade."""

    average_grade: JsonDecimal | None
    debts_count: int
    grades: list[StudentGradeRead]


class GradebookRowRead(GradeRead):
    """A grade as the teacher sees it in a group gradebook: with the student's name."""

    student_name: str
    record_book_no: str

    @classmethod
    def from_grade(cls, grade: Grade) -> "GradebookRowRead":
        return cls(
            **cls._fields(grade),
            student_name=grade.student.full_name,
            record_book_no=grade.student.record_book_no,
        )


class TeacherGradeRead(GradebookRowRead):
    """A row assigned to the teacher: with the student's current group and the subject."""

    group_id: int
    group_name: str
    subject_name: str

    @classmethod
    def from_grade(cls, grade: Grade) -> "TeacherGradeRead":
        return cls(
            **GradebookRowRead.from_grade(grade).model_dump(),
            group_id=grade.student.group.id,
            group_name=grade.student.group.name,
            subject_name=grade.subject.name,
        )
