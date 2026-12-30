"""Unit tests for the SQL repository layer."""

from datetime import date, datetime, timezone

import pytest

from habitflow.database import connect, init_db
from habitflow.repository import HabitRepository

CREATED_AT = datetime(2026, 12, 30, 8, 0, tzinfo=timezone.utc)
TODAY = date(2026, 12, 30)


@pytest.fixture
def connection(tmp_path):
    conn = connect(tmp_path / "repo.db")
    init_db(conn)
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def repo(connection):
    return HabitRepository(connection)


def make_habit(repo, name="Read", created_on=TODAY, **kwargs):
    return repo.create_habit(
        name=name,
        emoji=kwargs.get("emoji", "📚"),
        color=kwargs.get("color", "#6366f1"),
        created_on=created_on,
        created_at=CREATED_AT,
    )


class TestHabits:
    def test_create_and_get_round_trip(self, repo):
        habit = make_habit(repo)
        assert habit.id == 1
        assert habit.name == "Read"
        assert habit.emoji == "📚"
        assert habit.color == "#6366f1"
        assert habit.created_on == TODAY
        assert habit.archived is False
        assert habit.created_at == CREATED_AT
        assert repo.get_habit(1) == habit

    def test_get_missing_returns_none(self, repo):
        assert repo.get_habit(42) is None

    def test_list_orders_by_id_and_hides_archived_by_default(self, repo):
        first = make_habit(repo, "Read")
        second = make_habit(repo, "Run")
        repo.update_habit(first.id, archived=True)
        assert [habit.id for habit in repo.list_habits()] == [second.id]
        assert [habit.id for habit in repo.list_habits(include_archived=True)] == [first.id, second.id]

    def test_active_name_exists_is_case_insensitive_and_supports_exclusion(self, repo):
        habit = make_habit(repo, "Read")
        assert repo.active_name_exists("read") is True
        assert repo.active_name_exists("READ", exclude_id=habit.id) is False
        assert repo.active_name_exists("Run") is False

    def test_update_habit_fields(self, repo):
        habit = make_habit(repo, "Read")
        updated = repo.update_habit(habit.id, name="Read more", emoji="📖", color="#111111", archived=True)
        assert updated.name == "Read more"
        assert updated.emoji == "📖"
        assert updated.color == "#111111"
        assert updated.archived is True
        assert repo.active_name_exists("Read more") is False

    def test_update_without_changes_returns_current_row(self, repo):
        habit = make_habit(repo, "Read")
        assert repo.update_habit(habit.id) == habit

    def test_update_rejects_unknown_fields(self, repo):
        habit = make_habit(repo, "Read")
        with pytest.raises(ValueError):
            repo.update_habit(habit.id, color="#111111", **{"created_on": "2020-01-01"})

    def test_update_missing_returns_none(self, repo):
        assert repo.update_habit(99, name="Ghost") is None

    def test_delete_habit(self, repo):
        habit = make_habit(repo, "Read")
        assert repo.delete_habit(habit.id) is True
        assert repo.delete_habit(habit.id) is False
        assert repo.get_habit(habit.id) is None


class TestCheckins:
    def test_add_is_idempotent(self, repo):
        habit = make_habit(repo)
        assert repo.add_checkin(habit.id, TODAY, CREATED_AT) is True
        assert repo.add_checkin(habit.id, TODAY, CREATED_AT) is False
        assert repo.list_checkin_days(habit.id) == [TODAY]

    def test_list_is_sorted_and_filterable(self, repo):
        habit = make_habit(repo, created_on=date(2026, 12, 1))
        for day in (25, 20, 22, 30):
            repo.add_checkin(habit.id, date(2026, 12, day), CREATED_AT)
        assert repo.list_checkin_days(habit.id) == [
            date(2026, 12, 20),
            date(2026, 12, 22),
            date(2026, 12, 25),
            date(2026, 12, 30),
        ]
        assert repo.list_checkin_days(habit.id, start=date(2026, 12, 22)) == [
            date(2026, 12, 22),
            date(2026, 12, 25),
            date(2026, 12, 30),
        ]
        assert repo.list_checkin_days(habit.id, end=date(2026, 12, 22)) == [
            date(2026, 12, 20),
            date(2026, 12, 22),
        ]
        assert repo.list_checkin_days(
            habit.id, start=date(2026, 12, 21), end=date(2026, 12, 25)
        ) == [date(2026, 12, 22), date(2026, 12, 25)]

    def test_checkins_by_habit_groups_days(self, repo):
        first = make_habit(repo, "Read")
        second = make_habit(repo, "Run")
        repo.add_checkin(first.id, date(2026, 12, 29), CREATED_AT)
        repo.add_checkin(first.id, TODAY, CREATED_AT)
        repo.add_checkin(second.id, TODAY, CREATED_AT)
        assert repo.checkins_by_habit() == {
            first.id: {date(2026, 12, 29), TODAY},
            second.id: {TODAY},
        }

    def test_remove_checkin(self, repo):
        habit = make_habit(repo)
        repo.add_checkin(habit.id, TODAY, CREATED_AT)
        assert repo.remove_checkin(habit.id, TODAY) is True
        assert repo.remove_checkin(habit.id, TODAY) is False
        assert repo.list_checkin_days(habit.id) == []

    def test_export_rows_are_sorted_by_day_then_habit(self, repo):
        first = make_habit(repo, "读中文书", )
        second = make_habit(repo, "Run")
        repo.add_checkin(second.id, date(2026, 12, 30), CREATED_AT)
        repo.add_checkin(first.id, date(2026, 12, 30), CREATED_AT)
        repo.add_checkin(first.id, date(2026, 12, 29), CREATED_AT)
        rows = repo.export_rows()
        assert [(row.day, row.habit_id) for row in rows] == [
            (date(2026, 12, 29), first.id),
            (date(2026, 12, 30), first.id),
            (date(2026, 12, 30), second.id),
        ]
        assert rows[0].habit_name == "读中文书"
        assert rows[0].emoji == "📚"
        assert rows[0].checked_at == CREATED_AT
