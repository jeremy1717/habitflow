# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-30

### Added

- FastAPI backend with a small REST API for habits, check-ins, statistics and CSV export.
- Habit management: custom emoji and colour, rename and recolour, archive/restore
  (archived habits become read-only and free their name) and cascade delete.
- Streak engine: current streak with an end-of-day grace period, longest streak,
  7-day check-in count, 30-day completion rate measured from the habit start date
  and a 7-day strip on every habit.
- 30-day activity overview across active habits with daily counts, completion
  rates, check-ins in range, check-ins today and the best current streak.
- Dependency-free responsive web UI served by the app itself (no CDN, fonts or
  build step) with a 30-day activity chart, create/edit dialog, archive filter
  and toasts.
- `habitflow` command-line entry point with `--host`, `--port`, `--db` and
  `--version`, plus `HABITFLOW_HOST`, `HABITFLOW_PORT`, `HABITFLOW_DB` and
  `HABITFLOW_HOME` environment overrides.
- SQLite storage (WAL journal, foreign keys, schema versioning) in a per-user
  data directory.
- Pytest suite covering streaks, repository, configuration, CLI and every API
  endpoint, plus a dependency-light smoke script.
- GitHub Actions CI on Ubuntu, Windows and macOS with Python 3.11 and 3.13,
  issue forms, pull request template and Dependabot configuration.

[Unreleased]: https://github.com/jeremy1717/habitflow/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/jeremy1717/habitflow/releases/tag/v0.1.0
