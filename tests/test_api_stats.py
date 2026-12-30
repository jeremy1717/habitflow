"""HTTP API tests for overview statistics and CSV export."""

import csv
import io
from datetime import date, datetime


def seed_dashboard(client, api, clock):
    """Create three habits with check-ins spread across December 2026."""
    clock.value = date(2026, 12, 20)
    reading = api.create("Read", emoji="📚", color="#6366f1")
    running = api.create("Run", emoji="🏃", color="#f97316")
    api.checkin(reading["id"], "2026-12-20")

    clock.value = date(2026, 12, 21)
    api.checkin(reading["id"], "2026-12-21")

    clock.value = date(2026, 12, 22)
    meditation = api.create("Meditate", emoji="🧘", color="#10b981")

    clock.value = date(2026, 12, 28)
    api.checkin(reading["id"], "2026-12-28")

    clock.value = date(2026, 12, 29)
    api.checkin(reading["id"], "2026-12-29")
    api.checkin(running["id"], "2026-12-29")

    clock.value = date(2026, 12, 30)
    api.checkin(reading["id"], "2026-12-30")
    api.checkin(meditation["id"], "2026-12-30")
    response = client.patch(f"/api/habits/{meditation['id']}", json={"archived": True})
    assert response.status_code == 200
    return reading, running, meditation


class TestOverview:
    def test_empty_database(self, client):
        response = client.get("/api/stats/overview")
        assert response.status_code == 200
        body = response.json()
        assert body["today"] == "2026-12-30"
        assert body["days"] == 30
        assert body["total_habits"] == 0
        assert body["active_habits"] == 0
        assert body["archived_habits"] == 0
        assert body["checked_in_today"] == 0
        assert body["checkins_in_range"] == 0
        assert body["best_current_streak"] == 0
        assert len(body["daily"]) == 30
        assert body["daily"][0] == {"date": "2026-12-01", "count": 0, "rate": 0.0}
        assert body["daily"][-1] == {"date": "2026-12-30", "count": 0, "rate": 0.0}

    def test_totals_exclude_archived_habits(self, client, api, clock):
        reading, running, meditation = seed_dashboard(client, api, clock)
        body = client.get("/api/stats/overview").json()

        assert body["today"] == "2026-12-30"
        assert body["days"] == 30
        assert body["total_habits"] == 3
        assert body["active_habits"] == 2
        assert body["archived_habits"] == 1
        assert body["checked_in_today"] == 1
        assert body["checkins_in_range"] == 6
        assert body["best_current_streak"] == 3

    def test_daily_series(self, client, api, clock):
        seed_dashboard(client, api, clock)
        daily = {item["date"]: item for item in client.get("/api/stats/overview").json()["daily"]}

        assert len(daily) == 30
        assert daily["2026-12-01"] == {"date": "2026-12-01", "count": 0, "rate": 0.0}
        assert daily["2026-12-20"] == {"date": "2026-12-20", "count": 1, "rate": 0.5}
        assert daily["2026-12-21"] == {"date": "2026-12-21", "count": 1, "rate": 0.5}
        assert daily["2026-12-28"] == {"date": "2026-12-28", "count": 1, "rate": 0.5}
        assert daily["2026-12-29"] == {"date": "2026-12-29", "count": 2, "rate": 1.0}
        # The archived habit checked on the 30th is not counted.
        assert daily["2026-12-30"] == {"date": "2026-12-30", "count": 1, "rate": 0.5}
        # Days inside the window are present even without check-ins.
        assert daily["2026-12-27"] == {"date": "2026-12-27", "count": 0, "rate": 0.0}

    def test_custom_window_truncates_the_daily_series_only(self, client, api, clock):
        seed_dashboard(client, api, clock)
        body = client.get("/api/stats/overview", params={"days": 7}).json()

        assert body["days"] == 7
        assert len(body["daily"]) == 7
        assert body["daily"][0]["date"] == "2026-12-24"
        assert body["daily"][-1]["date"] == "2026-12-30"
        assert body["checkins_in_range"] == 4  # 28th, 29th (x2), 30th
        assert body["checked_in_today"] == 1
        assert body["best_current_streak"] == 3  # still computed from full history

    def test_single_day_window(self, client, api, clock):
        seed_dashboard(client, api, clock)
        body = client.get("/api/stats/overview", params={"days": 1}).json()
        assert body["daily"] == [{"date": "2026-12-30", "count": 1, "rate": 0.5}]
        assert body["checkins_in_range"] == 1

    def test_all_habits_archived(self, client, api, clock):
        reading, running, meditation = seed_dashboard(client, api, clock)
        for habit in (reading, running):
            client.patch(f"/api/habits/{habit['id']}", json={"archived": True})

        body = client.get("/api/stats/overview").json()
        assert body["total_habits"] == 3
        assert body["active_habits"] == 0
        assert body["archived_habits"] == 3
        assert body["checked_in_today"] == 0
        assert body["checkins_in_range"] == 0
        assert body["best_current_streak"] == 0
        assert all(item["count"] == 0 and item["rate"] == 0.0 for item in body["daily"])

    def test_invalid_window_sizes(self, client):
        for days in ("0", "366", "-5", "abc"):
            response = client.get("/api/stats/overview", params={"days": days})
            assert response.status_code == 422, f"days={days} -> {response.text}"
        assert client.get("/api/stats/overview", params={"days": 365}).status_code == 200


class TestExportCsv:
    def parse_csv(self, response):
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/csv")
        assert 'filename="habitflow-export.csv"' in response.headers["content-disposition"]
        return list(csv.reader(io.StringIO(response.content.decode("utf-8"))))

    def test_empty_export_contains_header_only(self, client):
        rows = self.parse_csv(client.get("/api/export.csv"))
        assert rows == [["habit_id", "habit_name", "emoji", "day", "checked_at"]]

    def test_export_includes_all_habits_and_unicode(self, client, api, clock):
        clock.value = date(2026, 12, 28)
        reading = api.create("读书", emoji="📚")
        api.checkin(reading["id"], "2026-12-28")
        clock.value = date(2026, 12, 29)
        api.checkin(reading["id"], "2026-12-29")
        clock.value = date(2026, 12, 30)
        running = api.create("Run", emoji="🏃")
        api.checkin(running["id"], "2026-12-30")
        client.patch(f"/api/habits/{running['id']}", json={"archived": True})

        rows = self.parse_csv(client.get("/api/export.csv"))
        assert rows[0] == ["habit_id", "habit_name", "emoji", "day", "checked_at"]
        assert len(rows) == 4
        assert rows[1][:4] == ["1", "读书", "📚", "2026-12-28"]
        assert rows[2][:4] == ["1", "读书", "📚", "2026-12-29"]
        # Archived habits keep their rows.
        assert rows[3][:4] == ["2", "Run", "🏃", "2026-12-30"]
        for row in rows[1:]:
            checked_at = datetime.fromisoformat(row[4].replace("Z", "+00:00"))
            assert checked_at.tzinfo is not None

    def test_deleting_a_habit_removes_its_export_rows(self, client, api, clock):
        reading = api.create("Read")
        api.checkin(reading["id"], "2026-12-30")
        client.delete(f"/api/habits/{reading['id']}")
        rows = self.parse_csv(client.get("/api/export.csv"))
        assert rows == [["habit_id", "habit_name", "emoji", "day", "checked_at"]]
