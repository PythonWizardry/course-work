from pydantic import BaseModel, Field

from app.models import AssessmentType, Grade, GradeStatus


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
        # Built by hand: `is_debt` is a method on Grade, so from_attributes can't read it.
        return cls(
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
