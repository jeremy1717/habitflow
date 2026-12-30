"""HTTP endpoints for managing habits."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from ..dependencies import get_service
from ..schemas import DayStatusOut, HabitCreate, HabitOut, HabitStatsOut, HabitUpdate
from ..services import HabitService, HabitWithStats

router = APIRouter(prefix="/api/habits", tags=["habits"])


def to_habit_out(item: HabitWithStats) -> HabitOut:
    """Convert a service snapshot into the API response model."""
    habit = item.habit
    stats = item.stats
    return HabitOut(
        id=habit.id,
        name=habit.name,
        emoji=habit.emoji,
        color=habit.color,
        created_on=habit.created_on,
        archived=habit.archived,
        created_at=habit.created_at,
        stats=HabitStatsOut(
            current_streak=stats.current_streak,
            longest_streak=stats.longest_streak,
            total_checkins=stats.total_checkins,
            checked_today=stats.checked_today,
            week_checkins=stats.week_checkins,
            completion_rate_30d=stats.completion_rate_30d,
        ),
        recent=[
            DayStatusOut(date=day_status.day, checked=day_status.checked)
            for day_status in item.recent
        ],
    )


@router.get("", response_model=list[HabitOut], summary="List habits with their stats")
def list_habits(
    include_archived: bool = Query(default=False, description="Also return archived habits."),
    service: HabitService = Depends(get_service),
) -> list[HabitOut]:
    return [to_habit_out(item) for item in service.list_habits(include_archived=include_archived)]


@router.post(
    "",
    response_model=HabitOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a habit",
)
def create_habit(
    payload: HabitCreate,
    service: HabitService = Depends(get_service),
) -> HabitOut:
    item = service.create_habit(name=payload.name, emoji=payload.emoji, color=payload.color)
    return to_habit_out(item)


@router.get("/{habit_id}", response_model=HabitOut, summary="Get one habit with its stats")
def get_habit(habit_id: int, service: HabitService = Depends(get_service)) -> HabitOut:
    return to_habit_out(service.get_habit(habit_id))


@router.patch("/{habit_id}", response_model=HabitOut, summary="Update, archive or restore a habit")
def update_habit(
    habit_id: int,
    payload: HabitUpdate,
    service: HabitService = Depends(get_service),
) -> HabitOut:
    return to_habit_out(service.update_habit(habit_id, payload.changes()))


@router.delete(
    "/{habit_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a habit and all of its check-ins",
)
def delete_habit(habit_id: int, service: HabitService = Depends(get_service)) -> Response:
    service.delete_habit(habit_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
