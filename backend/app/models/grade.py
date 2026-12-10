from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, ForeignKey, SmallInteger, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import AssessmentType, GradeStatus

if TYPE_CHECKING:
    from app.domain.grade_states import GradeState
    from app.models.student import Student
    from app.models.subject import Subject
    from app.models.teacher import Teacher


class Grade(Base):
    """One row = the current state of one enrollment (student, subject, semester).

    A retake updates the row; failed attempts are not kept as history.
    """

    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", "semester"),
        CheckConstraint("semester BETWEEN 1 AND 12", name="semester_range"),
        CheckConstraint("score BETWEEN 0 AND 100", name="score_range"),
        CheckConstraint("attempt BETWEEN 1 AND 3", name="attempt_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"))
    type: Mapped[AssessmentType] = mapped_column(Enum(AssessmentType, name="assessment_type"))
    semester: Mapped[int] = mapped_column(SmallInteger)
    score: Mapped[int | None] = mapped_column(SmallInteger)
    attempt: Mapped[int] = mapped_column(SmallInteger, default=1)
    # Column `state` in the DB. The Python name `status` leaves `state` free
    # for the State-pattern object (see the `state` property below).
    status: Mapped[GradeStatus] = mapped_column(
        "state", Enum(GradeStatus, name="grade_state"), default=GradeStatus.NOT_GRADED
    )

    student: Mapped["Student"] = relationship()
    subject: Mapped["Subject"] = relationship()
    teacher: Mapped["Teacher"] = relationship()

    @property
    def state(self) -> "GradeState":
        """State pattern: the behaviour object for the current `status`."""
        # Imported here, not at the top: grade_states imports app.models.enums, which loads
        # this module, so a top-level import would be circular when grade_states is imported first.
        from app.domain.grade_states import state_for

        # `status` is None on a new Grade until the column default is applied on flush.
        return state_for(self.status or GradeStatus.NOT_GRADED)

    def record(self, score: int, threshold: int) -> None:
        self.state.record(self, score, threshold)

    def is_debt(self) -> bool:
        return self.state.is_debt()
