from app.reports.academic_debts import AcademicDebtsReport
from app.reports.base import Report, ReportResult, Row
from app.reports.group_performance import GroupPerformanceReport
from app.reports.teacher_statistics import TeacherStatisticsReport

__all__ = [
    "AcademicDebtsReport",
    "GroupPerformanceReport",
    "Report",
    "ReportResult",
    "Row",
    "TeacherStatisticsReport",
]
