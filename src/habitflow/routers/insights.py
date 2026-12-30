"""HTTP endpoints for health checks, overview statistics and CSV export."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Query, Response

from .. import __version__
from ..dependencies import get_service
from ..schemas import DailyCountOut, HealthOut, OverviewOut
from ..services import HabitService

router = APIRouter(tags=["insights"])


@router.get("/api/health", response_model=HealthOut, summary="Liveness probe")
def health() -> HealthOut:
    return HealthOut(status="ok", version=__version__)


@router.get(
    "/api/stats/overview",
    response_model=OverviewOut,
    summary="Dashboard statistics for the trailing window",
)
def overview(
    days: int = Query(
        default=30,
        ge=1,
        le=365,
        description="Number of days to include in the daily series.",
    ),
    service: HabitService = Depends(get_service),
) -> OverviewOut:
    data = service.overview(days=days)
    return OverviewOut(
        today=data.today,
        days=data.days,
        total_habits=data.total_habits,
        active_habits=data.active_habits,
        archived_habits=data.archived_habits,
        checked_in_today=data.checked_in_today,
        checkins_in_range=data.checkins_in_range,
        best_current_streak=data.best_current_streak,
        daily=[DailyCountOut(date=item.day, count=item.count, rate=item.rate) for item in data.daily],
    )


@router.get(
    "/api/export.csv",
    summary="Download every check-in as a CSV file",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "CSV export of all check-ins."}},
)
def export_csv(service: HabitService = Depends(get_service)) -> Response:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(["habit_id", "habit_name", "emoji", "day", "checked_at"])
    for row in service.export_rows():
        writer.writerow(
            [row.habit_id, row.habit_name, row.emoji, row.day.isoformat(), row.checked_at.isoformat()]
        )
    return Response(
        content=buffer.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="habitflow-export.csv"'},
    )
