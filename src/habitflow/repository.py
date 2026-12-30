"""SQLite data access for habits and check-ins."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Optional


@dataclass(frozen=True)
class Habit:
    """A habit row as stored in the database."""

    id: int
    name: str
    emoji: str
    color: str
    created_on: date
    archived: bool
    created_at: datetime


@dataclass(frozen=True)
class ExportRow:
    """One check-in joined with its habit, ready to be exported."""

    habit_id: int
    habit_name: str
    emoji: str
    day: date
    checked_at: datetime


def _row_to_habit(row: sqlite3.Row) -> Habit:
    return Habit(
        id=int(row["id"]),
        name=row["name"],
        emoji=row["emoji"],
        color=row["color"],
        created_on=date.fromisoformat(row["created_on"]),
        archived=bool(row["archived"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


class HabitRepository:
    """All SQL statements for habits and check-ins live here."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    # -- habits ----------------------------------------------------------
    def list_habits(self, include_archived: bool = False) -> list[Habit]:
        sql = "SELECT * FROM habits"
        if not include_archived:
            sql += " WHERE archived = 0"
        sql += " ORDER BY id ASC"
        return [_row_to_habit(row) for row in self._conn.execute(sql)]

    def get_habit(self, habit_id: int) -> Optional[Habit]:
        row = self._conn.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
        return _row_to_habit(row) if row is not None else None

    def active_name_exists(self, name: str, exclude_id: Optional[int] = None) -> bool:
        sql = "SELECT 1 FROM habits WHERE archived = 0 AND name = ? COLLATE NOCASE"
        params: list[Any] = [name]
        if exclude_id is not None:
            sql += " AND id != ?"
            params.append(exclude_id)
        row = self._conn.execute(sql + " LIMIT 1", params).fetchone()
        return row is not None

    def create_habit(
        self,
        *,
        name: str,
        emoji: str,
        color: str,
        created_on: date,
        created_at: datetime,
    ) -> Habit:
        cursor = self._conn.execute(
            "INSERT INTO habits (name, emoji, color, created_on, archived, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (name, emoji, color, created_on.isoformat(), created_at.isoformat()),
        )
        self._conn.commit()
        habit = self.get_habit(int(cursor.lastrowid))
        assert habit is not None
        return habit

    def update_habit(self, habit_id: int, **changes: Any) -> Optional[Habit]:
        allowed = {"name", "emoji", "color", "archived"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unknown habit fields: {sorted(unknown)}")
        if not changes:
            return self.get_habit(habit_id)
        assignments: list[str] = []
        params: list[Any] = []
        for key, value in changes.items():
            assignments.append(f"{key} = ?")
            params.append(int(value) if key == "archived" else value)
        params.append(habit_id)
        self._conn.execute(
            f"UPDATE habits SET {', '.join(assignments)} WHERE id = ?",
            params,
        )
        self._conn.commit()
        return self.get_habit(habit_id)

    def delete_habit(self, habit_id: int) -> bool:
        cursor = self._conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
        self._conn.commit()
        return cursor.rowcount > 0

    # -- check-ins -------------------------------------------------------
    def list_checkin_days(
        self,
        habit_id: int,
        start: Optional[date] = None,
        end: Optional[date] = None,
    ) -> list[date]:
        sql = "SELECT day FROM checkins WHERE habit_id = ?"
        params: list[Any] = [habit_id]
        if start is not None:
            sql += " AND day >= ?"
            params.append(start.isoformat())
        if end is not None:
            sql += " AND day <= ?"
            params.append(end.isoformat())
        sql += " ORDER BY day ASC"
        return [date.fromisoformat(row["day"]) for row in self._conn.execute(sql, params)]

    def checkins_by_habit(self) -> dict[int, set[date]]:
        """Return every check-in grouped by habit id."""
        grouped: dict[int, set[date]] = {}
        for row in self._conn.execute("SELECT habit_id, day FROM checkins"):
            grouped.setdefault(int(row["habit_id"]), set()).add(date.fromisoformat(row["day"]))
        return grouped

    def add_checkin(self, habit_id: int, day: date, created_at: datetime) -> bool:
        """Insert a check-in. Return ``True`` if it was new, ``False`` if it already existed."""
        cursor = self._conn.execute(
            "INSERT OR IGNORE INTO checkins (habit_id, day, created_at) VALUES (?, ?, ?)",
            (habit_id, day.isoformat(), created_at.isoformat()),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def remove_checkin(self, habit_id: int, day: date) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM checkins WHERE habit_id = ? AND day = ?",
            (habit_id, day.isoformat()),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def export_rows(self) -> list[ExportRow]:
        rows = self._conn.execute(
            "SELECT h.id AS habit_id, h.name AS habit_name, h.emoji AS emoji, "
            "       c.day AS day, c.created_at AS checked_at "
            "FROM checkins AS c JOIN habits AS h ON h.id = c.habit_id "
            "ORDER BY c.day ASC, h.id ASC"
        )
        return [
            ExportRow(
                habit_id=int(row["habit_id"]),
                habit_name=row["habit_name"],
                emoji=row["emoji"],
                day=date.fromisoformat(row["day"]),
                checked_at=datetime.fromisoformat(row["checked_at"]),
            )
            for row in rows
        ]
