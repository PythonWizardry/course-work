from unittest.mock import Mock

import pytest

from app.reports import (
    AcademicDebtsReport,
    GroupPerformanceReport,
    ReportFactory,
    ReportType,
    TeacherStatisticsReport,
)


@pytest.mark.parametrize(
    ("report_type", "report_class"),
    [
        (ReportType.GROUP_PERFORMANCE, GroupPerformanceReport),
        (ReportType.TEACHER_STATISTICS, TeacherStatisticsReport),
        (ReportType.ACADEMIC_DEBTS, AcademicDebtsReport),
    ],
)
def test_create_returns_the_report_of_the_type(report_type, report_class):
    session = Mock()

    report = ReportFactory(session).create(report_type, {"group_id": 1})

    assert type(report) is report_class
    assert report.session is session
    assert report.params == {"group_id": 1}


def test_every_report_type_is_registered():
    factory = ReportFactory(Mock())

    for report_type in ReportType:
        factory.create(report_type)
