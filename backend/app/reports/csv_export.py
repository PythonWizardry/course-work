import csv
from io import StringIO

from app.reports.base import ReportResult


def to_csv(result: ReportResult) -> bytes:
    """A header line with the column names, then one line per row; None is an empty cell."""
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=result.columns)
    writer.writeheader()
    writer.writerows(result.rows)
    # "utf-8-sig" starts the file with a BOM, without which Excel garbles Cyrillic text.
    return buffer.getvalue().encode("utf-8-sig")
