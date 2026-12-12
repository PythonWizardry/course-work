"""Factory Method pattern: create a report object by its type."""

from enum import StrEnum
from typing import ClassVar

from sqlalchemy.orm import Session

from app.reports.academic_debts import AcademicDebtsReport
from app.reports.base import Report
from app.reports.group_performance import GroupPerformanceReport
from app.reports.teacher_statistics import TeacherStatisticsReport


class ReportType(StrEnum):
    """The available reports; the value is what appears in the URL."""

    GROUP_PERFORMANCE = "group-performance"
    TEACHER_STATISTICS = "teacher-statistics"
    ACADEMIC_DEBTS = "academic-debts"


class ReportFactory:
    """Factory Method (parameterized): the caller names a type and gets a `Report`.

    A new report = a new class + one line in the registry; callers don't change (OCP).
    """

    _registry: ClassVar[dict[ReportType, type[Report]]] = {
        ReportType.GROUP_PERFORMANCE: GroupPerformanceReport,
        ReportType.TEACHER_STATISTICS: TeacherStatisticsReport,
        ReportType.ACADEMIC_DEBTS: AcademicDebtsReport,
    }

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, report_type: ReportType, params: dict[str, int] | None = None) -> Report:
        return self._registry[report_type](self.session, params)
