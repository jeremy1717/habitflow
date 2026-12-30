"""Application services: business rules on top of the repository."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from .errors import (
    CheckinNotFoundError,
    HabitArchivedError,
    HabitNameConflictError,
    HabitNotFoundError,
    InvalidCheckinError,
    InvalidDateRangeError,
)
from .repository import ExportRow, Habit, HabitRepository
from .streaks import DayStatus, HabitStats, compute_stats, current_streak, recent_days


def utc_now() -> datetime:
    """Return the current UTC time without microseconds."""
    return datetime.now(timezone.utc).replace(microsecond=0)


@dataclass(frozen=True)
class HabitWithStats:
    """A habit together with everything the UI needs to render its card."""

    habit: Habit
    stats: HabitStats
    recent: list[DayStatus]


@dataclass(frozen=True)
class DailyCount:
    """How many active habits were completed on one day."""

    day: date
    count: int
    rate: float


@dataclass(frozen=True)
class Overview:
    """Aggregate statistics for the dashboard."""

    today: date
    days: int
    total_habits: int
    active_habits: int
    archived_habits: int
    checked_in_today: int
    checkins_in_range: int
    best_current_streak: int
    daily: list[DailyCount]


class HabitService:
    """Coordinates validation and persistence for one request."""

    def __init__(self, repository: HabitRepository, today: date) -> None:
        self._repo = repository
        self.today = today

    # -- helpers ---------------------------------------------------------
    def _require_habit(self, habit_id: int) -> Habit:
        habit = self._repo.get_habit(habit_id)
        if habit is None:
            raise HabitNotFoundError(habit_id)
        return habit

    def _snapshot(self, habit: Habit, days: set[date]) -> HabitWithStats:
        return HabitWithStats(
            habit=habit,
            stats=compute_stats(habit, days, self.today),
            recent=recent_days(days, self.today, 7),
        )

    def _snapshot_one(self, habit: Habit) -> HabitWithStats:
        return self._snapshot(habit, set(self._repo.list_checkin_days(habit.id)))

    @staticmethod
    def _clean_name(name: str) -> str:
        cleaned = " ".join(str(name).split())
        if not cleaned:
            raise ValueError("Habit name must not be empty.")
        return cleaned

    # -- habits ----------------------------------------------------------
    def list_habits(self, include_archived: bool = False) -> list[HabitWithStats]:
        habits = self._repo.list_habits(include_archived=include_archived)
        grouped = self._repo.checkins_by_habit()
        return [self._snapshot(habit, grouped.get(habit.id, set())) for habit in habits]

    def get_habit(self, habit_id: int) -> HabitWithStats:
        return self._snapshot_one(self._require_habit(habit_id))

    def create_habit(
        self,
        *,
        name: str,
        emoji: str = "✅",
        color: str = "#6366f1",
    ) -> HabitWithStats:
        clean_name = self._clean_name(name)
        if self._repo.active_name_exists(clean_name):
            raise HabitNameConflictError(clean_name)
        try:
            habit = self._repo.create_habit(
                name=clean_name,
                emoji=emoji,
                color=color,
                created_on=self.today,
                created_at=utc_now(),
            )
        except sqlite3.IntegrityError as exc:
            raise HabitNameConflictError(clean_name) from exc
        return self._snapshot(habit, set())

    def update_habit(self, habit_id: int, changes: dict[str, Any]) -> HabitWithStats:
        habit = self._require_habit(habit_id)
        allowed = {"name", "emoji", "color", "archived"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unsupported habit fields: {sorted(unknown)}")
        updates: dict[str, Any] = {}
        if "name" in changes:
            updates["name"] = self._clean_name(changes["name"])
        for field in ("emoji", "color", "archived"):
            if field in changes:
                updates[field] = changes[field]
        target_archived = bool(updates.get("archived", habit.archived))
        target_name = updates.get("name", habit.name)
        if not target_archived and self._repo.active_name_exists(target_name, exclude_id=habit_id):
            raise HabitNameConflictError(target_name)
        try:
            updated = self._repo.update_habit(habit_id, **updates)
        except sqlite3.IntegrityError as exc:
            raise HabitNameConflictError(target_name) from exc
        assert updated is not None
        return self._snapshot_one(updated)

    def delete_habit(self, habit_id: int) -> None:
        if not self._repo.delete_habit(habit_id):
            raise HabitNotFoundError(habit_id)

    # -- check-ins -------------------------------------------------------
    def add_checkin(self, habit_id: int, day: date) -> bool:
        """Record a check-in. Return ``True`` when it was newly created."""
        habit = self._require_habit(habit_id)
        if habit.archived:
            raise HabitArchivedError(habit_id)
        if day > self.today:
            raise InvalidCheckinError("You cannot check in for a future date.")
        if day < habit.created_on:
            raise InvalidCheckinError(
                "Check-ins cannot be earlier than the habit start date "
                f"({habit.created_on.isoformat()})."
            )
        return self._repo.add_checkin(habit_id, day, utc_now())

    def remove_checkin(self, habit_id: int, day: date) -> None:
        habit = self._require_habit(habit_id)
        if habit.archived:
            raise HabitArchivedError(habit_id)
        if not self._repo.remove_checkin(habit_id, day):
            raise CheckinNotFoundError(habit_id, day)

    def list_checkins(
        self,
        habit_id: int,
        start: Optional[date] = None,
        end: Optional[date] = None,
    ) -> list[date]:
        self._require_habit(habit_id)
        if start is not None and end is not None and start > end:
            raise InvalidDateRangeError("start must be on or before end.")
        return self._repo.list_checkin_days(habit_id, start, end)

    # -- insights --------------------------------------------------------
    def export_rows(self) -> list[ExportRow]:
        return self._repo.export_rows()

    def overview(self, days: int = 30) -> Overview:
        if not 1 <= days <= 365:
            raise ValueError("days must be between 1 and 365.")
        all_habits = self._repo.list_habits(include_archived=True)
        active = [habit for habit in all_habits if not habit.archived]
        active_ids = {habit.id for habit in active}
        grouped = self._repo.checkins_by_habit()
        start = self.today - timedelta(days=days - 1)

        counts_by_day: dict[date, int] = {}
        for habit_id in active_ids:
            for day in grouped.get(habit_id, set()):
                if start <= day <= self.today:
                    counts_by_day[day] = counts_by_day.get(day, 0) + 1

        active_count = len(active)
        daily: list[DailyCount] = []
        for offset in range(days):
            day = start + timedelta(days=offset)
            count = counts_by_day.get(day, 0)
            rate = round(count / active_count, 4) if active_count else 0.0
            daily.append(DailyCount(day=day, count=count, rate=min(rate, 1.0)))

        best = max(
            (current_streak(grouped.get(habit.id, set()), self.today) for habit in active),
            default=0,
        )
        return Overview(
            today=self.today,
            days=days,
            total_habits=len(all_habits),
            active_habits=active_count,
            archived_habits=len(all_habits) - active_count,
            checked_in_today=counts_by_day.get(self.today, 0),
            checkins_in_range=sum(counts_by_day.values()),
            best_current_streak=best,
            daily=daily,
        )
