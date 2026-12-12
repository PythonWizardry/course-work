from enum import StrEnum
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import get_report_factory, require_admin
from app.reports.base import ReportResult
from app.reports.csv_export import to_csv
from app.reports.factory import ReportFactory, ReportType

# All reports are for the dean's office (see the use case diagram).
router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(require_admin)])

Factory = Annotated[ReportFactory, Depends(get_report_factory)]


class ReportFormat(StrEnum):
    JSON = "json"
    CSV = "csv"


@router.get("/{report_type}", response_model=ReportResult)
def get_report(
    report_type: ReportType,
    factory: Factory,
    group_id: int | None = None,
    year_of_study: Annotated[int | None, Query(ge=1, le=6)] = None,
    output: Annotated[ReportFormat, Query(alias="format")] = ReportFormat.JSON,
):
    """A report as a table. Teacher statistics takes no filters and ignores them."""
    filters = {"group_id": group_id, "year_of_study": year_of_study}
    params = {name: value for name, value in filters.items() if value is not None}
    result = factory.create(report_type, params).generate()
    if output == ReportFormat.CSV:
        return Response(
            to_csv(result),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{report_type}.csv"'},
        )
    return result
