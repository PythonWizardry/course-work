from app.reports.base import ReportResult
from app.reports.csv_export import to_csv


def test_text_that_looks_like_a_formula_is_kept_as_text():
    names = ["=HYPERLINK(1)", "+1", "-x", "@SUM(1)", "Ann"]
    result = ReportResult("T", ["name", "score"], [{"name": n, "score": -5} for n in names])

    lines = to_csv(result).decode("utf-8-sig").splitlines()

    assert lines == [
        "name,score",
        "'=HYPERLINK(1),-5",
        "'+1,-5",
        "'-x,-5",
        "'@SUM(1),-5",
        "Ann,-5",
    ]
