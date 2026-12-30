"""Minimal end-to-end smoke test used by CI and local checks."""

from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from habitflow.app import create_app


def main() -> None:
    with TemporaryDirectory() as tmp:
        app = create_app(database_path=Path(tmp) / "smoke.db")
        with TestClient(app) as client:
            health = client.get("/api/health")
            assert health.status_code == 200 and health.json()["status"] == "ok"

            created = client.post("/api/habits", json={"name": "Ship a release", "emoji": "🚀"})
            assert created.status_code == 201
            habit = created.json()
            checkin = client.put(f"/api/habits/{habit['id']}/checkins/{habit['created_on']}")
            assert checkin.status_code == 201

            stats = client.get(f"/api/habits/{habit['id']}").json()["stats"]
            assert stats["checked_today"] is True and stats["current_streak"] == 1

            overview = client.get("/api/stats/overview").json()
            assert overview["checked_in_today"] == 1

            export = client.get("/api/export.csv")
            assert export.status_code == 200 and habit["name"] in export.content.decode("utf-8")

            page = client.get("/")
            assert page.status_code == 200 and "HabitFlow" in page.text
    print("Smoke test passed.")


if __name__ == "__main__":
    main()
