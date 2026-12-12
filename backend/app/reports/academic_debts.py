from sqlalchemy import select

from app.domain.grade_states import state_for
from app.models import Grade, GradeStatus, Group, Student, Subject, Teacher
from app.reports.base import Report, Row
from app.reports.common import fetch_rows, filter_by_group

# The State classes decide what a debt is; the query only asks them.
_DEBT_STATUSES = [status for status in GradeStatus if state_for(status).is_debt()]


class AcademicDebtsReport(Report):
    """Template Method, concrete class: every grade that is an academic debt now.

    Filters: `group_id`, `year_of_study`.
    """

    title = "Academic debts"
    columns = [
        "group",
        "student",
        "record_book_no",
        "subject",
        "semester",
        "score",
        "state",
        "teacher",
    ]

    def fetch_data(self) -> list[Row]:
        query = (
            select(
                Group.name.label("group"),
                Student.full_name.label("student"),
                Student.record_book_no,
                Subject.name.label("subject"),
                Grade.semester,
                Grade.score,
                Grade.status.label("state"),
                Teacher.full_name.label("teacher"),
            )
            .select_from(Grade)
            .join(Student, Grade.student_id == Student.id)
            .join(Group, Student.group_id == Group.id)
            .join(Subject, Grade.subject_id == Subject.id)
            .join(Teacher, Grade.teacher_id == Teacher.id)
            .where(Grade.status.in_(_DEBT_STATUSES))
        )
        return fetch_rows(self.session, filter_by_group(query, self.params))

    def aggregate(self, rows: list[Row]) -> list[Row]:
        """No totals here: the debts are only put in reading order."""
        return sorted(rows, key=lambda r: (r["group"], r["student"], r["semester"], r["subject"]))
