"""FastAPI dependency providers."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Iterator

from fastapi import Depends, Request

from .database import connect
from .repository import HabitRepository
from .services import HabitService


def get_connection(request: Request) -> Iterator[sqlite3.Connection]:
    """Yield a fresh SQLite connection for one request and close it afterwards."""
    connection = connect(request.app.state.database_path)
    try:
        yield connection
    finally:
        connection.close()


def get_repository(connection: sqlite3.Connection = Depends(get_connection)) -> HabitRepository:
    return HabitRepository(connection)


def get_today(request: Request) -> date:
    """Return the application's notion of "today" (overridable in tests)."""
    provider = request.app.state.today
    return provider() if callable(provider) else provider


def get_service(
    repository: HabitRepository = Depends(get_repository),
    today: date = Depends(get_today),
) -> HabitService:
    return HabitService(repository, today)
