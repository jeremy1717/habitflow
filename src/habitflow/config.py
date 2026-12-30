"""Application settings and default file locations."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "habitflow"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DB_FILE_NAME = "habitflow.db"


def default_data_dir() -> Path:
    """Return the per-user directory that stores HabitFlow data."""
    override = os.environ.get("HABITFLOW_HOME")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base) / APP_NAME
        return Path.home() / "AppData" / "Roaming" / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / APP_NAME


def default_database_path() -> Path:
    """Return the SQLite file path (``HABITFLOW_DB`` wins if set)."""
    override = os.environ.get("HABITFLOW_DB")
    if override:
        return Path(override).expanduser()
    return default_data_dir() / DB_FILE_NAME


@dataclass(frozen=True)
class Settings:
    """Runtime settings resolved from environment variables."""

    database_path: Path
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT

    @classmethod
    def from_env(cls) -> "Settings":
        host = os.environ.get("HABITFLOW_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
        raw_port = os.environ.get("HABITFLOW_PORT", str(DEFAULT_PORT)).strip()
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ValueError(f"HABITFLOW_PORT must be an integer, got {raw_port!r}.") from exc
        if not 1 <= port <= 65535:
            raise ValueError("HABITFLOW_PORT must be between 1 and 65535.")
        return cls(database_path=default_database_path(), host=host, port=port)
