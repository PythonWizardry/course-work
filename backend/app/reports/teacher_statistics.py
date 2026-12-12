from itertools import groupby

from sqlalchemy import select

from app.models import Grade, Teacher
from app.reports.base import Report, Row
from app.reports.common import fetch_rows, mean


class TeacherStatisticsReport(Report):
    """Template Method, concrete class: the average score each teacher has given."""

    title = "Teacher statistics"
    columns = ["teacher", "department", "graded", "average_score"]

    def fetch_data(self) -> list[Row]:
        """One line per grade row; a teacher without any gives one line with no score."""
        query = (
            select(
                Teacher.id.label("teacher_id"),
                Teacher.full_name.label("teacher"),
                Teacher.department,
                Grade.score,
            )
            .outerjoin(Grade, Grade.teacher_id == Teacher.id)
            # The id keeps two teachers with the same name apart.
            .order_by(Teacher.full_name, Teacher.id)
        )
        return fetch_rows(self.session, query)

    def aggregate(self, rows: list[Row]) -> list[Row]:
        result = []
        key = lambda r: (r["teacher_id"], r["teacher"], r["department"])  # noqa: E731
        for (_, name, department), lines in groupby(rows, key=key):
            scores = [line["score"] for line in lines if line["score"] is not None]
            result.append(
                {
                    "teacher": name,
                    "department": department,
                    "graded": len(scores),
                    "average_score": mean(scores),
                }
            )
        return result
