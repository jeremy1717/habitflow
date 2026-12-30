"""Shared pytest fixtures for the HabitFlow test suite."""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from habitflow.app import create_app


class Clock:
    """A controllable replacement for ``date.today()``."""

    def __init__(self, value: date) -> None:
        self.value = value

    def __call__(self) -> date:
        return self.value


@pytest.fixture
def clock() -> Clock:
    return Clock(date(2026, 12, 30))


@pytest.fixture
def app(tmp_path, clock):
    return create_app(database_path=tmp_path / "habitflow-test.db", today=clock)


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


class ApiHelper:
    """Convenience wrappers around the public HTTP API."""

    def __init__(self, client: TestClient) -> None:
        self.client = client

    def create(self, name: str = "Read 20 pages", **overrides):
        payload = {"name": name, **overrides}
        response = self.client.post("/api/habits", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    def checkin(self, habit_id: int, day: str, expected: int = 201):
        response = self.client.put(f"/api/habits/{habit_id}/checkins/{day}")
        assert response.status_code == expected, response.text
        return response.json()

    def habit(self, habit_id: int):
        response = self.client.get(f"/api/habits/{habit_id}")
        assert response.status_code == 200, response.text
        return response.json()


@pytest.fixture
def api(client) -> ApiHelper:
    return ApiHelper(client)
