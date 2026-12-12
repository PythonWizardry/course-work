import csv
from io import StringIO

from app.reports.base import ReportResult, Row

# Excel runs a cell that starts with one of these as a formula ("CSV injection").
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _as_text(row: Row) -> Row:
    """Put a quote before text that would be a formula, so Excel shows it as text."""
    return {
        column: f"'{value}"
        if isinstance(value, str) and value.startswith(_FORMULA_START)
        else value
        for column, value in row.items()
    }


def to_csv(result: ReportResult) -> bytes:
    """A header line with the column names, then one line per row; None is an empty cell."""
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=result.columns)
    writer.writeheader()
    writer.writerows(_as_text(row) for row in result.rows)
    # "utf-8-sig" starts the file with a BOM, without which Excel garbles Cyrillic text.
    return buffer.getvalue().encode("utf-8-sig")
