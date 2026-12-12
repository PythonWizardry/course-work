"""Template Method skeleton, tested with a fake report (no database)."""

from unittest.mock import Mock

import pytest

from app.reports import Report, ReportResult, Row


class NumbersReport(Report):
    title = "Numbers"
    columns = ["number"]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.calls: list[str] = []

    def fetch_data(self) -> list[Row]:
        self.calls.append("fetch_data")
        return [{"number": 2}, {"number": 1}]

    def aggregate(self, rows: list[Row]) -> list[Row]:
        self.calls.append("aggregate")
        return sorted(rows, key=lambda row: row["number"])


def test_generate_runs_the_steps_in_order_and_builds_the_result():
    report = NumbersReport(Mock())

    result = report.generate()

    assert report.calls == ["fetch_data", "aggregate"]
    assert result == ReportResult("Numbers", ["number"], [{"number": 1}, {"number": 2}])


def test_params_default_to_no_filters():
    assert NumbersReport(Mock()).params == {}
    assert NumbersReport(Mock(), {"group_id": 3}).params == {"group_id": 3}


def test_report_without_all_steps_cannot_be_created():
    class Incomplete(Report):
        def fetch_data(self) -> list[Row]:
            return []

    with pytest.raises(TypeError):
        Incomplete(Mock())
