"""HTTP API tests for check-ins, streak rules and date validation."""

from datetime import date

import pytest


class TestCreatingCheckins:
    def test_checkin_flow(self, client, api):
        habit = api.create("Read")
        first = client.put("/api/habits/1/checkins/2026-12-30")
        assert first.status_code == 201
        assert first.json() == {"habit_id": 1, "day": "2026-12-30", "created": True}

        again = client.put("/api/habits/1/checkins/2026-12-30")
        assert again.status_code == 200
        assert again.json() == {"habit_id": 1, "day": "2026-12-30", "created": False}

        refreshed = api.habit(habit["id"])
        assert refreshed["stats"]["checked_today"] is True
        assert refreshed["stats"]["current_streak"] == 1
        assert refreshed["stats"]["longest_streak"] == 1
        assert refreshed["stats"]["total_checkins"] == 1
        assert refreshed["stats"]["week_checkins"] == 1
        assert refreshed["stats"]["completion_rate_30d"] == 1.0
        assert refreshed["recent"][-1] == {"date": "2026-12-30", "checked": True}
        assert [item["checked"] for item in refreshed["recent"]].count(True) == 1

    def test_future_dates_are_rejected(self, client, api):
        api.create("Read")
        response = client.put("/api/habits/1/checkins/2026-12-31")
        assert response.status_code == 422
        assert "future" in response.json()["detail"]

    def test_dates_before_creation_are_rejected(self, client, api):
        api.create("Read")
        response = client.put("/api/habits/1/checkins/2026-12-29")
        assert response.status_code == 422
        assert "start date" in response.json()["detail"]
        assert "2026-12-30" in response.json()["detail"]

    @pytest.mark.parametrize("raw", ["2026-13-01", "2026-02-30", "not-a-date", "20261230"])
    def test_malformed_dates_are_rejected(self, client, api, raw):
        api.create("Read")
        response = client.put(f"/api/habits/1/checkins/{raw}")
        assert response.status_code == 422

    def test_unknown_habit(self, client):
        response = client.put("/api/habits/999/checkins/2026-12-30")
        assert response.status_code == 404
        assert response.json() == {"detail": "Habit 999 was not found."}


class TestStreaksOverTime:
    def test_streak_survives_until_a_full_day_is_missed(self, client, api, clock):
        habit = api.create("Read")
        api.checkin(habit["id"], "2026-12-30")

        clock.value = date(2026, 12, 31)
        api.checkin(habit["id"], "2026-12-30", expected=200)
        api.checkin(habit["id"], "2026-12-31")
        stats = api.habit(habit["id"])["stats"]
        assert stats["current_streak"] == 2
        assert stats["longest_streak"] == 2
        assert stats["checked_today"] is True

        # New Year's Day: nothing checked yet, but the streak is still alive.
        clock.value = date(2027, 1, 1)
        stats = api.habit(habit["id"])["stats"]
        assert stats["checked_today"] is False
        assert stats["current_streak"] == 2
        assert stats["longest_streak"] == 2
        assert stats["week_checkins"] == 2
        assert stats["completion_rate_30d"] == round(2 / 3, 4)

        # Skipping January 1st breaks the current streak while the best stays.
        clock.value = date(2027, 1, 2)
        stats = api.habit(habit["id"])["stats"]
        assert stats["current_streak"] == 0
        assert stats["longest_streak"] == 2

        # Backfilling the missed day revives and extends the streak.
        api.checkin(habit["id"], "2027-01-01")
        stats = api.habit(habit["id"])["stats"]
        assert stats["current_streak"] == 3
        assert stats["longest_streak"] == 3

        api.checkin(habit["id"], "2027-01-02")
        stats = api.habit(habit["id"])["stats"]
        assert stats["current_streak"] == 4
        assert stats["longest_streak"] == 4

    def test_backfilling_a_gap_joins_two_runs(self, client, api, clock):
        clock.value = date(2026, 12, 26)
        habit = api.create("Read")
        clock.value = date(2026, 12, 30)
        api.checkin(habit["id"], "2026-12-27")
        api.checkin(habit["id"], "2026-12-29")
        api.checkin(habit["id"], "2026-12-30")
        stats = api.habit(habit["id"])["stats"]
        assert stats["current_streak"] == 2
        assert stats["longest_streak"] == 2

        api.checkin(habit["id"], "2026-12-28")
        stats = api.habit(habit["id"])["stats"]
        assert stats["current_streak"] == 4
        assert stats["longest_streak"] == 4
        assert stats["total_checkins"] == 4


class TestRemovingCheckins:
    def test_delete_checkin(self, client, api):
        habit = api.create("Read")
        api.checkin(habit["id"], "2026-12-30")
        response = client.delete("/api/habits/1/checkins/2026-12-30")
        assert response.status_code == 204
        assert response.content == b""

        stats = api.habit(habit["id"])["stats"]
        assert stats["total_checkins"] == 0
        assert stats["current_streak"] == 0
        assert stats["checked_today"] is False

        missing = client.delete("/api/habits/1/checkins/2026-12-30")
        assert missing.status_code == 404
        assert missing.json() == {"detail": "No check-in on 2026-12-30 for habit 1."}

    def test_delete_unknown_habit(self, client):
        response = client.delete("/api/habits/999/checkins/2026-12-30")
        assert response.status_code == 404
        assert response.json() == {"detail": "Habit 999 was not found."}


class TestArchivedHabits:
    def test_archived_habits_are_read_only(self, client, api):
        habit = api.create("Read")
        api.checkin(habit["id"], "2026-12-30")
        assert client.patch(f"/api/habits/{habit['id']}", json={"archived": True}).status_code == 200

        put = client.put("/api/habits/1/checkins/2026-12-30")
        assert put.status_code == 409
        assert "Archived habits are read-only" in put.json()["detail"]

        delete = client.delete("/api/habits/1/checkins/2026-12-30")
        assert delete.status_code == 409
        assert "Archived habits are read-only" in delete.json()["detail"]

        # History stays visible while the habit is archived.
        listed = client.get("/api/habits/1/checkins")
        assert listed.status_code == 200
        assert listed.json() == {"habit_id": 1, "days": ["2026-12-30"]}
        assert api.habit(habit["id"])["stats"]["total_checkins"] == 1

        client.patch(f"/api/habits/{habit['id']}", json={"archived": False})
        assert client.delete("/api/habits/1/checkins/2026-12-30").status_code == 204


class TestListCheckins:
    def test_range_filters(self, client, api, clock):
        clock.value = date(2026, 12, 26)
        habit = api.create("Read")
        clock.value = date(2026, 12, 30)
        for day in ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-30"):
            api.checkin(habit["id"], day)

        assert client.get("/api/habits/1/checkins").json() == {
            "habit_id": 1,
            "days": ["2026-12-26", "2026-12-27", "2026-12-28", "2026-12-30"],
        }
        assert client.get("/api/habits/1/checkins", params={"start": "2026-12-27"}).json()["days"] == [
            "2026-12-27",
            "2026-12-28",
            "2026-12-30",
        ]
        assert client.get("/api/habits/1/checkins", params={"end": "2026-12-28"}).json()["days"] == [
            "2026-12-26",
            "2026-12-27",
            "2026-12-28",
        ]
        assert client.get(
            "/api/habits/1/checkins", params={"start": "2026-12-27", "end": "2026-12-28"}
        ).json()["days"] == ["2026-12-27", "2026-12-28"]
        assert client.get(
            "/api/habits/1/checkins", params={"start": "2026-12-29", "end": "2026-12-28"}
        ).json() == {"detail": "start must be on or before end."}
        assert client.get("/api/habits/1/checkins", params={"start": "oops"}).status_code == 422

    def test_list_unknown_habit(self, client):
        response = client.get("/api/habits/999/checkins")
        assert response.status_code == 404
        assert response.json() == {"detail": "Habit 999 was not found."}

    def test_empty_history(self, client, api):
        api.create("Read")
        assert client.get("/api/habits/1/checkins").json() == {"habit_id": 1, "days": []}
