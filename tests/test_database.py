"""Tests for the SQLite schema and connection helpers."""

import sqlite3

import pytest

from habitflow.database import SCHEMA_VERSION, connect, init_db
from habitflow.repository import HabitRepository


def test_connect_creates_parent_directories(tmp_path):
    db_path = tmp_path / "nested" / "deeper" / "habits.db"
    connection = connect(db_path)
    try:
        assert db_path.exists()
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        connection.close()


def test_init_db_creates_tables_and_version(tmp_path):
    connection = connect(tmp_path / "db.sqlite")
    try:
        init_db(connection)
        tables = {
            row["name"]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        assert {"habits", "checkins", "meta"} <= tables
        version = connection.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()[0]
        assert int(version) == SCHEMA_VERSION
    finally:
        connection.close()


def test_init_db_is_idempotent(tmp_path):
    connection = connect(tmp_path / "db.sqlite")
    try:
        init_db(connection)
        init_db(connection)
        count = connection.execute("SELECT COUNT(*) FROM meta WHERE key = 'schema_version'").fetchone()[0]
        assert count == 1
    finally:
        connection.close()


def test_init_db_rejects_newer_schema(tmp_path):
    connection = connect(tmp_path / "db.sqlite")
    try:
        init_db(connection)
        connection.execute("UPDATE meta SET value = '999' WHERE key = 'schema_version'")
        connection.commit()
        with pytest.raises(RuntimeError, match="newer than supported"):
            init_db(connection)
    finally:
        connection.close()


def test_deleting_a_habit_cascades_to_checkins(tmp_path):
    connection = connect(tmp_path / "db.sqlite")
    try:
        init_db(connection)
        connection.execute(
            "INSERT INTO habits (name, emoji, color, created_on, archived, created_at) "
            "VALUES ('Read', '📚', '#6366f1', '2026-12-30', 0, '2026-12-30T08:00:00+00:00')"
        )
        habit_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
        connection.execute(
            "INSERT INTO checkins (habit_id, day, created_at) VALUES (?, '2026-12-30', '2026-12-30T09:00:00+00:00')",
            (habit_id,),
        )
        connection.commit()

        HabitRepository(connection).delete_habit(habit_id)

        assert connection.execute("SELECT COUNT(*) FROM checkins").fetchone()[0] == 0
    finally:
        connection.close()


def test_active_habit_names_are_unique_case_insensitively(tmp_path):
    connection = connect(tmp_path / "db.sqlite")
    try:
        init_db(connection)
        insert = (
            "INSERT INTO habits (name, emoji, color, created_on, archived, created_at) "
            "VALUES (?, '📚', '#6366f1', '2026-12-30', ?, '2026-12-30T08:00:00+00:00')"
        )
        connection.execute(insert, ("Read", 0))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(insert, ("read", 0))
        # Archived habits are outside the partial unique index.
        connection.execute(insert, ("READ", 1))
        connection.commit()
    finally:
        connection.close()
