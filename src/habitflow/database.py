"""SQLite connection handling and schema creation."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS habits (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    emoji      TEXT    NOT NULL,
    color      TEXT    NOT NULL,
    created_on TEXT    NOT NULL,
    archived   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_habits_active_name
    ON habits (name COLLATE NOCASE)
    WHERE archived = 0;

CREATE TABLE IF NOT EXISTS checkins (
    habit_id   INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day        TEXT    NOT NULL,
    created_at TEXT    NOT NULL,
    PRIMARY KEY (habit_id, day)
);

CREATE INDEX IF NOT EXISTS idx_checkins_day ON checkins (day);
"""


def connect(database_path: str | Path) -> sqlite3.Connection:
    """Open a connection with foreign keys and a busy timeout enabled."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def init_db(connection: sqlite3.Connection) -> None:
    """Create the tables if needed and record the schema version."""
    connection.executescript(_SCHEMA)
    row = connection.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    if row is None:
        connection.execute(
            "INSERT INTO meta (key, value) VALUES ('schema_version', ?)",
            (str(SCHEMA_VERSION),),
        )
    elif int(row["value"]) > SCHEMA_VERSION:
        raise RuntimeError(
            f"Database schema version {row['value']} is newer than supported version "
            f"{SCHEMA_VERSION}. Please upgrade HabitFlow."
        )
    connection.commit()
