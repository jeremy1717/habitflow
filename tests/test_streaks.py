"""Tests for the pure streak and statistics helpers."""

from datetime import date, datetime, timezone

import pytest

from habitflow.repository import Habit
from habitflow.streaks import compute_stats, current_streak, longest_streak, recent_days

TODAY = date(2026, 12, 30)


def make_habit(created_on: date = TODAY) -> Habit:
    return Habit(
        id=1,
        name="Read",
        emoji="📚",
        color="#6366f1",
        created_on=created_on,
        archived=False,
        created_at=datetime(2026, 12, 30, 8, 0, tzinfo=timezone.utc),
    )


class TestCurrentStreak:
    def test_empty_history(self):
        assert current_streak([], TODAY) == 0

    def test_checked_today_only(self):
        assert current_streak([TODAY], TODAY) == 1

    def test_checked_yesterday_only_is_still_alive(self):
        assert current_streak([date(2026, 12, 29)], TODAY) == 1

    def test_counts_backwards_from_today(self):
        days = [date(2026, 12, 28), date(2026, 12, 29), TODAY]
        assert current_streak(days, TODAY) == 3

    def test_grace_period_when_today_is_still_open(self):
        days = [date(2026, 12, 28), date(2026, 12, 29)]
        assert current_streak(days, TODAY) == 2

    def test_missing_a_full_day_breaks_the_streak(self):
        assert current_streak([date(2026, 12, 28)], TODAY) == 0

    def test_duplicates_and_order_do_not_matter(self):
        days = [date(2026, 12, 29), TODAY, TODAY, date(2026, 12, 29)]
        assert current_streak(days, TODAY) == 2

    def test_future_dates_are_ignored(self):
        assert current_streak([date(2026, 12, 31)], TODAY) == 0


class TestLongestStreak:
    def test_empty_history(self):
        assert longest_streak([]) == 0

    def test_single_day(self):
        assert longest_streak([TODAY]) == 1

    def test_unsorted_consecutive_days(self):
        days = [date(2026, 12, 29), date(2026, 12, 31), date(2026, 12, 30)]
        assert longest_streak(days) == 3

    def test_returns_best_run_across_gaps(self):
        days = [
            date(2026, 12, 1),
            date(2026, 12, 2),
            date(2026, 12, 10),
            date(2026, 12, 11),
            date(2026, 12, 12),
            date(2026, 12, 20),
        ]
        assert longest_streak(days) == 3

    def test_duplicates_are_ignored(self):
        days = [date(2026, 12, 1), date(2026, 12, 1), date(2026, 12, 2)]
        assert longest_streak(days) == 2

    def test_streak_crosses_month_and_year_boundaries(self):
        days = [date(2025, 12, 30), date(2025, 12, 31), date(2026, 1, 1)]
        assert longest_streak(days) == 3


class TestComputeStats:
    def test_habit_created_today_and_checked(self):
        stats = compute_stats(make_habit(), {TODAY}, TODAY)
        assert stats.current_streak == 1
        assert stats.longest_streak == 1
        assert stats.total_checkins == 1
        assert stats.checked_today is True
        assert stats.week_checkins == 1
        assert stats.completion_rate_30d == 1.0

    def test_habit_created_today_not_checked(self):
        stats = compute_stats(make_habit(), set(), TODAY)
        assert stats.completion_rate_30d == 0.0
        assert stats.current_streak == 0
        assert stats.checked_today is False

    def test_completion_rate_is_denominated_by_habit_age(self):
        habit = make_habit(date(2026, 12, 25))  # 6 days old including today
        days = {date(2026, 12, 25), date(2026, 12, 29), TODAY}
        stats = compute_stats(habit, days, TODAY)
        assert stats.completion_rate_30d == 0.5  # 3 of 6 days
        assert stats.week_checkins == 3
        assert stats.total_checkins == 3

    def test_completion_rate_uses_a_30_day_window_for_old_habits(self):
        habit = make_habit(date(2026, 1, 1))
        days = {date(2026, 10, 1), TODAY}  # 1 check-in inside the window
        stats = compute_stats(habit, days, TODAY)
        assert stats.total_checkins == 2
        assert stats.completion_rate_30d == round(1 / 30, 4)
        assert stats.week_checkins == 1

    def test_week_window_is_the_seven_days_ending_today(self):
        habit = make_habit(date(2026, 12, 1))
        days = {date(2026, 12, 23), date(2026, 12, 24), TODAY}
        stats = compute_stats(habit, days, TODAY)
        assert stats.week_checkins == 2  # 23rd falls outside the 24th-30th window

    def test_streak_fields_with_gap(self):
        habit = make_habit(date(2026, 12, 1))
        days = {
            date(2026, 12, 20),
            date(2026, 12, 21),
            date(2026, 12, 22),
            date(2026, 12, 28),
            date(2026, 12, 29),
        }
        stats = compute_stats(habit, days, TODAY)
        assert stats.current_streak == 2
        assert stats.longest_streak == 3
        assert stats.checked_today is False


class TestRecentDays:
    def test_returns_seven_days_oldest_first(self):
        days = [date(2026, 12, 28), TODAY]
        recent = recent_days(days, TODAY, 7)
        assert len(recent) == 7
        assert recent[0].day == date(2026, 12, 24)
        assert recent[-1].day == TODAY
        assert [item.checked for item in recent] == [False, False, False, False, True, False, True]

    def test_custom_length(self):
        recent = recent_days([], TODAY, 3)
        assert [item.day for item in recent] == [
            date(2026, 12, 28),
            date(2026, 12, 29),
            date(2026, 12, 30),
        ]
        assert all(item.checked is False for item in recent)
