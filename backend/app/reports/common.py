"""Helpers shared by the concrete reports."""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Select
from sqlalchemy.orm import Session

from app.models import Group
from app.reports.base import Row


def fetch_rows(session: Session, query: Select) -> list[Row]:
    """Run a query; each result line becomes a dict keyed by the selected column labels."""
    return [dict(line) for line in session.execute(query).mappings()]


def filter_by_group(query: Select, params: dict[str, int]) -> Select:
    """Apply the optional `group_id` and `year_of_study` filters to a query over groups."""
    if "group_id" in params:
        query = query.where(Group.id == params["group_id"])
    if "year_of_study" in params:
        query = query.where(Group.year_of_study == params["year_of_study"])
    return query


def mean(values: list[int | float]) -> float | None:
    """The average rounded half-up to 2 places, or None for no values."""
    if not values:
        return None
    total = sum((Decimal(str(value)) for value in values), Decimal(0))
    return float((total / len(values)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
