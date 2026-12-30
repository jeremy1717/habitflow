"""HTTP endpoints for daily check-ins."""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from ..dependencies import get_service
from ..schemas import CheckinListOut, CheckinResult
from ..services import HabitService

router = APIRouter(prefix="/api/habits/{habit_id}/checkins", tags=["check-ins"])


@router.get("", response_model=CheckinListOut, summary="List check-in days for a habit")
def list_checkins(
    habit_id: int,
    start: Optional[date] = Query(default=None, description="First day to include (inclusive)."),
    end: Optional[date] = Query(default=None, description="Last day to include (inclusive)."),
    service: HabitService = Depends(get_service),
) -> CheckinListOut:
    days = service.list_checkins(habit_id, start=start, end=end)
    return CheckinListOut(habit_id=habit_id, days=days)


@router.put(
    "/{day}",
    response_model=CheckinResult,
    summary="Check in for a day (idempotent)",
    responses={status.HTTP_201_CREATED: {"description": "A new check-in was created."}},
)
def put_checkin(
    habit_id: int,
    day: date,
    response: Response,
    service: HabitService = Depends(get_service),
) -> CheckinResult:
    created = service.add_checkin(habit_id, day)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return CheckinResult(habit_id=habit_id, day=day, created=created)


@router.delete("/{day}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove a check-in")
def delete_checkin(
    habit_id: int,
    day: date,
    service: HabitService = Depends(get_service),
) -> Response:
    service.remove_checkin(habit_id, day)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
