from itertools import groupby

from sqlalchemy import Float, cast, select

from app.models import Group, Student
from app.reports.base import Report, Row
from app.reports.common import fetch_rows, filter_by_group, mean


class GroupPerformanceReport(Report):
    """Template Method, concrete class: how each group performs, by year of study.

    Filters: `group_id`, `year_of_study`.
    """

    title = "Group performance"
    columns = [
        "group",
        "year_of_study",
        "students",
        "average_grade",
        "students_with_debts",
        "debts",
    ]

    def fetch_data(self) -> list[Row]:
        """One line per student; a group without students gives one line with no student."""
        query = (
            select(
                Group.name.label("group"),
                Group.year_of_study,
                Student.id.label("student_id"),
                cast(Student.average_grade, Float).label("average_grade"),
                Student.debts_count,
            )
            .outerjoin(Student, Student.group_id == Group.id)
            .order_by(Group.year_of_study, Group.name)
        )
        return fetch_rows(self.session, filter_by_group(query, self.params))

    def aggregate(self, rows: list[Row]) -> list[Row]:
        result = []
        # groupby needs the lines of one group to be adjacent: fetch_data orders them.
        for (name, year), lines in groupby(rows, key=lambda r: (r["group"], r["year_of_study"])):
            students = [line for line in lines if line["student_id"] is not None]
            averages = [s["average_grade"] for s in students if s["average_grade"] is not None]
            result.append(
                {
                    "group": name,
                    "year_of_study": year,
                    "students": len(students),
                    "average_grade": mean(averages),
                    "students_with_debts": sum(1 for s in students if s["debts_count"]),
                    "debts": sum(s["debts_count"] for s in students),
                }
            )
        return result
