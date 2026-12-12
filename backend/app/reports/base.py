"""Template Method pattern: the fixed skeleton of report generation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar, final

from sqlalchemy.orm import Session

# One table line: column name -> value.
type Row = dict[str, str | int | float | None]


@dataclass(frozen=True)
class ReportResult:
    """A finished report as a table; each row has a value for every column."""

    title: str
    columns: list[str]
    rows: list[Row]


class Report(ABC):
    """Template Method: `generate()` fixes the steps, subclasses fill them in.

    Reports only read, so they query the session directly instead of using repositories.
    """

    title: ClassVar[str]
    columns: ClassVar[list[str]]

    def __init__(self, session: Session, params: dict[str, int] | None = None) -> None:
        self.session = session
        self.params = params or {}

    @final
    def generate(self) -> ReportResult:
        """The template method: fetch, aggregate, build. Subclasses must not override it."""
        return self.build_result(self.aggregate(self.fetch_data()))

    @abstractmethod
    def fetch_data(self) -> list[Row]:
        """Read the raw rows from the database, applying the filters in `params`."""

    @abstractmethod
    def aggregate(self, rows: list[Row]) -> list[Row]:
        """Turn the raw rows into the rows of the report."""

    def build_result(self, data: list[Row]) -> ReportResult:
        return ReportResult(title=self.title, columns=list(self.columns), rows=data)
