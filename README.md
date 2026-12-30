# HabitFlow

[![CI](https://github.com/jeremy1717/habitflow/actions/workflows/ci.yml/badge.svg)](https://github.com/jeremy1717/habitflow/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> A friendly, local-first habit tracker with streaks, check-ins, daily insights and a modern web UI.

English | [简体中文](README.zh-CN.md)

HabitFlow is a small full-stack application: a FastAPI + SQLite backend, a JSON
API with OpenAPI docs and a dependency-free web interface served by the app
itself. Your data lives in a single SQLite file on your machine — no account,
no cloud, no telemetry.

## Features

- **Daily check-ins** — tap any of the last seven days on a habit card, backfill
  missed days (from the habit's start date up to today) and undo by tapping again.
- **A real streak engine** — current streak with an end-of-day grace period,
  longest streak, 7-day check-in count and a 30-day completion rate measured
  from the day a habit was created.
- **30-day activity overview** — daily check-in counts and completion rates
  across active habits, check-ins today, check-ins in range and the best current
  streak, visualised as a bar chart.
- **Complete habit management** — name, emoji and accent colour; archive and
  restore (archived habits are read-only and keep their history); delete with
  cascade; case-insensitive unique names among active habits.
- **Friendly web UI** — responsive layout, native `<dialog>` form with live
  preview, accessible controls, toast notifications and no external requests
  (no CDN, no web fonts, no build step).
- **CSV export** — one click or one request downloads every check-in, including
  archived habits.
- **Clean JSON API** — interactive Swagger UI at `/api/docs`, predictable status
  codes (`201`/`200`/`204`/`404`/`409`/`422`) and consistent `{"detail": ...}`
  error bodies.
- **Local-first storage** — SQLite in WAL mode with foreign keys, schema
  versioning and per-user default locations; configurable via flags or env vars.
- **Tested and cross-platform** — pytest suite plus a smoke script, with CI on
  Linux, macOS and Windows for Python 3.11 and 3.13.

## Installation

### From source

```bash
git clone https://github.com/jeremy1717/habitflow.git
cd habitflow

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e .
```

Requirements: Python 3.11 or newer.

## Quick start

```bash
habitflow
```

```text
HabitFlow 0.1.0 is running at http://127.0.0.1:8000 (database: /home/you/.local/share/habitflow/habitflow.db)
```

Open <http://127.0.0.1:8000> in your browser, create a habit and start checking in.
The same server is also available with `python -m habitflow`.

Prefer the API? Everything the UI does is a documented JSON endpoint:

```bash
# Create a habit
curl -X POST http://127.0.0.1:8000/api/habits \
  -H "Content-Type: application/json" \
  -d '{"name": "Read every day", "emoji": "📚"}'

# Check in for today (idempotent: 201 when created, 200 when already checked)
curl -X PUT http://127.0.0.1:8000/api/habits/1/checkins/2026-12-30

# Dashboard statistics for the last 30 days
curl "http://127.0.0.1:8000/api/stats/overview?days=30"

# Download all check-ins as CSV
curl -O http://127.0.0.1:8000/api/export.csv
```

## Usage

```text
habitflow [--host HOST] [--port PORT] [--db PATH] [--version]
```

| Option | Description |
| --- | --- |
| `--host HOST` | Interface to bind (default `127.0.0.1`). |
| `--port PORT` | Port to listen on, `1`–`65535` (default `8000`). |
| `--db PATH` | Path to the SQLite database file. |
| `--version` | Print the version and exit. |

Environment variables (command-line flags take precedence):

| Variable | Description |
| --- | --- |
| `HABITFLOW_HOST` | Interface to bind. |
| `HABITFLOW_PORT` | Port to listen on. |
| `HABITFLOW_DB` | Full path to the SQLite database file (highest-precedence data setting). |
| `HABITFLOW_HOME` | Directory that holds `habitflow.db`. |

Default data locations:

| Platform | Default database |
| --- | --- |
| Windows | `%APPDATA%\habitflow\habitflow.db` |
| macOS | `~/Library/Application Support/habitflow/habitflow.db` |
| Linux | `$XDG_DATA_HOME/habitflow/habitflow.db` (or `~/.local/share/habitflow/habitflow.db`) |

### HTTP API

Base path `/api`. Full interactive documentation lives at `/api/docs`; the
OpenAPI schema is served at `/api/openapi.json`.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Liveness probe: `{"status": "ok", "version": "0.1.0"}`. |
| `GET` | `/api/habits?include_archived=false` | List habits with their stats and last seven days. |
| `POST` | `/api/habits` | Create a habit (`201`). Body: `name`, optional `emoji` (`✅`) and `color` (`#6366f1`). |
| `GET` | `/api/habits/{habit_id}` | Fetch one habit. |
| `PATCH` | `/api/habits/{habit_id}` | Update `name`, `emoji`, `color` and/or `archived`. |
| `DELETE` | `/api/habits/{habit_id}` | Delete a habit and its check-ins (`204`). |
| `GET` | `/api/habits/{habit_id}/checkins?start=&end=` | List check-in days, optionally bounded (inclusive). |
| `PUT` | `/api/habits/{habit_id}/checkins/{day}` | Check in for a day. `201` if created, `200` if it already existed. |
| `DELETE` | `/api/habits/{habit_id}/checkins/{day}` | Remove a check-in (`204`). |
| `GET` | `/api/stats/overview?days=30` | Dashboard statistics and daily series (`days` between `1` and `365`). |
| `GET` | `/api/export.csv` | Every check-in as UTF-8 CSV (`habit_id,habit_name,emoji,day,checked_at`). |

Status codes: `404` for unknown habits or check-ins, `409` for duplicate active
names or check-in changes on archived habits, `422` for invalid payloads, dates
or ranges. Validation errors use FastAPI's standard `detail` array; domain
errors return `{"detail": "message"}`.

### How streaks and rates are calculated

- **Current streak** counts consecutive checked-in days ending today. If today
  has not been checked in yet, counting starts from yesterday — today is not
  considered missed until it is over.
- **Longest streak** is the longest run of consecutive checked-in days in the
  habit's history.
- **7-day count** covers today and the six days before it.
- **30-day completion rate** divides check-ins by eligible days in the trailing
  30-day window, where eligible days start at the later of `today - 29` and the
  habit's creation date. A habit created today has a rate of `1.0` once checked
  in and `0.0` before that.
- **Overview statistics** only count active (non-archived) habits; the best
  current streak is still computed from each active habit's full history, even
  when the requested daily window is shorter.

## Project structure

```text
habitflow/
├── .github/                        # CI workflow, issue forms, PR template, Dependabot
├── scripts/
│   └── smoke.py                    # Minimal end-to-end smoke check used by CI
├── src/habitflow/
│   ├── __init__.py                 # version information
│   ├── __main__.py                 # `python -m habitflow` entry point
│   ├── app.py                      # FastAPI application factory
│   ├── cli.py                      # `habitflow` command-line entry point
│   ├── config.py                   # environment variables and data locations
│   ├── database.py                 # SQLite connection helper, schema and versioning
│   ├── dependencies.py             # per-request service wiring
│   ├── errors.py                   # domain exceptions mapped to HTTP errors
│   ├── repository.py               # SQL queries for habits, check-ins and exports
│   ├── schemas.py                  # Pydantic request/response models
│   ├── services.py                 # business rules and validation
│   ├── streaks.py                  # pure streak and statistics functions
│   ├── routers/                    # HTTP routers (habits, check-ins, insights)
│   └── static/                     # HTML, CSS, vanilla JS and favicon
├── tests/                          # pytest suite
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"

python -m pytest                 # unit + API tests
python scripts/smoke.py          # end-to-end smoke check
node --check src/habitflow/static/app.js   # optional JS syntax check
```

The front end has no build step: edit files in `src/habitflow/static/` and
reload the page. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

[MIT](LICENSE) © 2026 Jack Mart
