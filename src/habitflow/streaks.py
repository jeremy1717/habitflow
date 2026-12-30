"""Pure date math for streaks and habit statistics."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable

from .repository import Habit


@dataclass(frozen=True)
class DayStatus:
    """Whether a habit was checked on a particular day."""

    day: date
    checked: bool


@dataclass(frozen=True)
class HabitStats:
    """Derived numbers shown on a habit card."""

    current_streak: int
    longest_streak: int
    total_checkins: int
    checked_today: bool
    week_checkins: int
    completion_rate_30d: float


def current_streak(days: Iterable[date], today: date) -> int:
    """Count consecutive checked days ending today.

    If today has not been checked yet, the streak may still be alive from
    yesterday (a day is not "missed" until it is over), so counting starts at
    yesterday. Once a full day is skipped the streak drops to zero.
    """
    checked = set(days)
    cursor = today if today in checked else today - timedelta(days=1)
    streak = 0
    while cursor in checked:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak(days: Iterable[date]) -> int:
    """Return the length of the longest run of consecutive checked days."""
    ordered = sorted(set(days))
    best = 0
    run = 0
    previous: date | None = None
    for day in ordered:
        if previous is not None and day - previous == timedelta(days=1):
            run += 1
        else:
            run = 1
        best = max(best, run)
        previous = day
    return best


def compute_stats(habit: Habit, days: Iterable[date], today: date) -> HabitStats:
    """Build the stats block for one habit.

    ``completion_rate_30d`` divides the check-ins in the trailing 30-day window
    by the number of days the habit existed in that window, so a habit created
    this week is not penalised for the days before it existed.
    """
    checked = set(days)
    week_start = today - timedelta(days=6)
    month_start = max(today - timedelta(days=29), habit.created_on)
    eligible_days = max(0, (today - month_start).days + 1)
    month_checkins = sum(1 for day in checked if month_start <= day <= today)
    completion = round(month_checkins / eligible_days, 4) if eligible_days else 0.0
    return HabitStats(
        current_streak=current_streak(checked, today),
        longest_streak=longest_streak(checked),
        total_checkins=len(checked),
        checked_today=today in checked,
        week_checkins=sum(1 for day in checked if week_start <= day <= today),
        completion_rate_30d=completion,
    )


def recent_days(days: Iterable[date], today: date, length: int = 7) -> list[DayStatus]:
    """Return the trailing ``length`` days (oldest first), ending on ``today``."""
    checked = set(days)
    result: list[DayStatus] = []
    for offset in range(length - 1, -1, -1):
        day = today - timedelta(days=offset)
        result.append(DayStatus(day=day, checked=day in checked))
    return result
