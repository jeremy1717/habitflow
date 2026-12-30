# Contributing to HabitFlow

Thanks for taking the time to improve **HabitFlow**! Contributions of every
size — bug reports, documentation fixes, new features and tests — are welcome.

## Reporting bugs and requesting features

- Please search the [existing issues](https://github.com/jeremy1717/habitflow/issues)
  first to avoid duplicates.
- Use the issue templates (bug report / feature request) when opening a new issue.
- For security problems, please do **not** open a public issue; contact the
  maintainer privately instead.

## Development setup

HabitFlow supports Python 3.11 and newer.

```bash
git clone https://github.com/jeremy1717/habitflow.git
cd habitflow

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

You can also run the app without installing it:

```bash
python -m habitflow --help
```

## Project layout

| Path | Purpose |
| --- | --- |
| `src/habitflow/app.py` | FastAPI application factory, static files and error handling |
| `src/habitflow/cli.py` | `habitflow` command-line entry point |
| `src/habitflow/config.py` | Environment variables and default data locations |
| `src/habitflow/database.py` | SQLite connection helper, schema and versioning |
| `src/habitflow/repository.py` | SQL queries for habits, check-ins and exports |
| `src/habitflow/streaks.py` | Pure streak and statistics functions |
| `src/habitflow/services.py` | Business rules, validation and domain errors |
| `src/habitflow/schemas.py` | Pydantic request/response models |
| `src/habitflow/errors.py` | Domain exception hierarchy mapped to HTTP errors |
| `src/habitflow/routers/` | Thin HTTP routers for habits, check-ins and insights |
| `src/habitflow/static/` | Vanilla HTML/CSS/JS front end (no build step) |
| `tests/` | Pytest suite (unit and end-to-end API tests) |
| `scripts/smoke.py` | Minimal end-to-end smoke check used by CI |

Layers should stay separate: routers translate HTTP to service calls, business
rules live in `services.py`, SQL lives in `repository.py`, streak maths lives in
`streaks.py` as pure functions, and the front end only talks to the JSON API.

## Running the tests

```bash
python -m pytest
python scripts/smoke.py
```

If you touch the front end, make sure `src/habitflow/static/app.js` still parses:

```bash
node --check src/habitflow/static/app.js
```

Please add tests for every behaviour change and make sure the whole suite passes
on your platform before opening a pull request.

## Coding style

- Follow [PEP 8](https://peps.python.org/pep-0008/) and the existing code style
  (4-space indentation, type hints, short docstrings).
- Keep the front end dependency-free: no CDNs, web fonts or build tooling.
- Keep user-facing text in English, plain and accessible.
- Database access goes through the repository; do not run SQL in routers.
- Write clear commit messages using
  [Conventional Commits](https://www.conventionalcommits.org/):

  ```text
  feat(streaks): add weekly completion summary
  fix(service): reject check-ins on archived habits
  docs: describe the HABITFLOW_DB variable
  test: cover renaming an archived habit
  ```

## Pull requests

1. Fork the repository and create a topic branch:
   `git switch -c feat/my-new-feature`.
2. Make your change, add tests and run the test suite.
3. Update `CHANGELOG.md` under the `[Unreleased]` section for user-facing changes.
4. Open a pull request and fill in the pull request template.

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE).
