"""Tests for the web UI shell, static assets, API docs and health endpoint."""

from habitflow import __version__


def test_index_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    for snippet in (
        "<title>HabitFlow",
        "/static/styles.css",
        "/static/app.js",
        'id="habit-dialog"',
        'id="habit-grid"',
        'id="activity-chart"',
        'id="show-archived"',
    ):
        assert snippet in html


def test_static_javascript(client):
    response = client.get("/static/app.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    body = response.text
    assert '"use strict"' in body
    assert "/api/habits" in body
    assert "/api/stats/overview" in body
    assert "showModal" in body


def test_static_stylesheet(client):
    response = client.get("/static/styles.css")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/css")
    body = response.text
    assert "--accent" in body
    assert ".habit-card" in body
    assert "@media" in body


def test_favicon(client):
    response = client.get("/favicon.svg")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert "<svg" in response.text


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_openapi_schema_lists_the_public_api(client):
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "HabitFlow"
    assert schema["info"]["version"] == __version__
    expected_paths = {
        "/api/health",
        "/api/habits",
        "/api/habits/{habit_id}",
        "/api/habits/{habit_id}/checkins",
        "/api/habits/{habit_id}/checkins/{day}",
        "/api/stats/overview",
        "/api/export.csv",
    }
    assert expected_paths <= set(schema["paths"])


def test_interactive_docs_page(client):
    response = client.get("/api/docs")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "swagger" in response.text.lower()


def test_unknown_api_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}
