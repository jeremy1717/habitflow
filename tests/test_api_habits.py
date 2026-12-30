"""HTTP API tests for habit CRUD, validation and archive rules."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from habitflow.app import create_app

VALID_DEFAULTS = {
    "current_streak": 0,
    "longest_streak": 0,
    "total_checkins": 0,
    "checked_today": False,
    "week_checkins": 0,
    "completion_rate_30d": 0.0,
}


class TestCreateHabit:
    def test_create_with_defaults(self, client):
        response = client.post("/api/habits", json={"name": "Read 20 pages"})
        assert response.status_code == 201
        body = response.json()
        assert body["id"] == 1
        assert body["name"] == "Read 20 pages"
        assert body["emoji"] == "✅"
        assert body["color"] == "#6366f1"
        assert body["created_on"] == "2026-12-30"
        assert body["archived"] is False
        created_at = datetime.fromisoformat(body["created_at"].replace("Z", "+00:00"))
        assert created_at.tzinfo is not None
        assert body["stats"] == VALID_DEFAULTS
        assert len(body["recent"]) == 7
        assert body["recent"][0]["date"] == "2026-12-24"
        assert body["recent"][-1] == {"date": "2026-12-30", "checked": False}

    def test_create_with_custom_fields_normalises_values(self, client):
        response = client.post(
            "/api/habits",
            json={"name": "  Read   every\tday ", "emoji": "📚", "color": "#AABBCC"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["name"] == "Read every day"
        assert body["emoji"] == "📚"
        assert body["color"] == "#aabbcc"

    def test_create_accepts_maximum_length_name(self, client):
        response = client.post("/api/habits", json={"name": "x" * 60})
        assert response.status_code == 201
        assert len(response.json()["name"]) == 60

    def test_ids_increment(self, client, api):
        first = api.create("First")
        second = api.create("Second")
        assert (first["id"], second["id"]) == (1, 2)

    def test_validation_rejects_bad_payloads(self, client):
        bad_payloads = [
            {},
            {"name": ""},
            {"name": "   "},
            {"name": "x" * 61},
            {"name": "Read", "color": "red"},
            {"name": "Read", "color": "#fff"},
            {"name": "Read", "color": "#gggggg"},
            {"name": "Read", "color": 123456},
            {"name": "Read", "emoji": ""},
            {"name": "Read", "emoji": "   "},
            {"name": "Read", "emoji": "x" * 9},
            {"name": "Read", "unknown": "field"},
        ]
        for payload in bad_payloads:
            response = client.post("/api/habits", json=payload)
            assert response.status_code == 422, f"{payload!r} -> {response.text}"

    def test_non_json_body_is_rejected(self, client):
        response = client.post("/api/habits", json=["Read"])
        assert response.status_code == 422

    def test_duplicate_active_names_are_rejected_case_insensitively(self, client, api):
        api.create("Read")
        for name in ("Read", "read", "  READ  "):
            response = client.post("/api/habits", json={"name": name})
            assert response.status_code == 409, f"{name!r} -> {response.text}"
            assert "already exists" in response.json()["detail"]

    def test_archiving_frees_the_name_and_restoring_conflicts(self, client, api):
        original = api.create("Read")
        archived = client.patch(f"/api/habits/{original['id']}", json={"archived": True})
        assert archived.status_code == 200

        replacement = api.create("Read")
        assert replacement["id"] != original["id"]

        restore = client.patch(f"/api/habits/{original['id']}", json={"archived": False})
        assert restore.status_code == 409
        assert "already exists" in restore.json()["detail"]

        client.delete(f"/api/habits/{replacement['id']}")
        restored = client.patch(f"/api/habits/{original['id']}", json={"archived": False})
        assert restored.status_code == 200
        assert restored.json()["archived"] is False

    def test_deleting_frees_the_name(self, client, api):
        first = api.create("Read")
        client.delete(f"/api/habits/{first['id']}")
        second = api.create("Read")
        assert second["id"] != first["id"]


class TestListAndGetHabits:
    def test_empty_list(self, client):
        response = client.get("/api/habits")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_hides_archived_by_default(self, client, api):
        reading = api.create("Read")
        running = api.create("Run")
        client.patch(f"/api/habits/{reading['id']}", json={"archived": True})

        default = client.get("/api/habits").json()
        assert [habit["name"] for habit in default] == ["Run"]

        everything = client.get("/api/habits", params={"include_archived": "true"}).json()
        assert [habit["name"] for habit in everything] == ["Read", "Run"]
        assert everything[0]["archived"] is True
        assert everything[1]["archived"] is False
        assert running["id"] == 2

    def test_get_single_habit(self, client, api):
        created = api.create("Read", emoji="📚", color="#0ea5e9")
        response = client.get(f"/api/habits/{created['id']}")
        assert response.status_code == 200
        assert response.json() == created

    def test_get_unknown_habit(self, client):
        response = client.get("/api/habits/999")
        assert response.status_code == 404
        assert response.json() == {"detail": "Habit 999 was not found."}


class TestUpdateHabit:
    def test_partial_updates(self, client, api):
        habit = api.create("Read")
        response = client.patch(
            f"/api/habits/{habit['id']}",
            json={"name": "Read more", "emoji": "📖", "color": "#10B981"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["name"] == "Read more"
        assert body["emoji"] == "📖"
        assert body["color"] == "#10b981"
        assert body["archived"] is False
        assert client.get(f"/api/habits/{habit['id']}").json() == body

    def test_archiving_and_restoring(self, client, api):
        habit = api.create("Read")
        archived = client.patch(f"/api/habits/{habit['id']}", json={"archived": True}).json()
        assert archived["archived"] is True
        assert client.get("/api/habits").json() == []

        restored = client.patch(f"/api/habits/{habit['id']}", json={"archived": False}).json()
        assert restored["archived"] is False
        assert [item["id"] for item in client.get("/api/habits").json()] == [habit["id"]]

    def test_renaming_an_archived_habit_has_no_conflict(self, client, api):
        habit = api.create("Read")
        client.patch(f"/api/habits/{habit['id']}", json={"archived": True})
        api.create("Reading")
        response = client.patch(f"/api/habits/{habit['id']}", json={"name": "Reading"})
        assert response.status_code == 200
        assert response.json()["name"] == "Reading"
        assert response.json()["archived"] is True

    def test_rename_conflict(self, client, api):
        first = api.create("Read")
        api.create("Run")
        response = client.patch(f"/api/habits/{first['id']}", json={"name": "run"})
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_unknown_habit(self, client):
        response = client.patch("/api/habits/999", json={"name": "Ghost"})
        assert response.status_code == 404
        assert response.json() == {"detail": "Habit 999 was not found."}

    def test_invalid_update_payloads(self, client, api):
        habit = api.create("Read")
        bad_payloads = [
            {},
            {"name": None},
            {"archived": None},
            {"name": "   "},
            {"name": "x" * 61},
            {"color": "blue"},
            {"color": None},
            {"emoji": "x" * 9},
            {"unknown": True},
        ]
        for payload in bad_payloads:
            response = client.patch(f"/api/habits/{habit['id']}", json=payload)
            assert response.status_code == 422, f"{payload!r} -> {response.text}"

    def test_unchanged_name_is_not_a_conflict(self, client, api):
        habit = api.create("Read")
        response = client.patch(f"/api/habits/{habit['id']}", json={"name": "Read"})
        assert response.status_code == 200
        assert response.json()["name"] == "Read"


class TestDeleteHabit:
    def test_delete_returns_no_content(self, client, api):
        habit = api.create("Read")
        response = client.delete(f"/api/habits/{habit['id']}")
        assert response.status_code == 204
        assert response.content == b""
        assert client.get(f"/api/habits/{habit['id']}").status_code == 404
        assert client.get("/api/habits").json() == []

    def test_delete_unknown_habit(self, client):
        response = client.delete("/api/habits/999")
        assert response.status_code == 404
        assert response.json() == {"detail": "Habit 999 was not found."}

    def test_delete_twice_returns_404_the_second_time(self, client, api):
        habit = api.create("Read")
        assert client.delete(f"/api/habits/{habit['id']}").status_code == 204
        assert client.delete(f"/api/habits/{habit['id']}").status_code == 404


def test_data_persists_across_app_restarts(tmp_path, clock):
    db_path = tmp_path / "persistent.db"
    with TestClient(create_app(database_path=db_path, today=clock)) as first_client:
        response = first_client.post("/api/habits", json={"name": "Read", "emoji": "📚"})
        assert response.status_code == 201
        first_client.put("/api/habits/1/checkins/2026-12-30")

    with TestClient(create_app(database_path=db_path, today=clock)) as second_client:
        habits = second_client.get("/api/habits").json()
        assert len(habits) == 1
        assert habits[0]["name"] == "Read"
        assert habits[0]["stats"]["checked_today"] is True
        assert habits[0]["stats"]["total_checkins"] == 1
