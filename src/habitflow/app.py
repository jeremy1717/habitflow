"""FastAPI application factory for HabitFlow."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable, Union

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import default_database_path
from .database import connect, init_db
from .errors import HabitFlowError
from .routers import checkins, habits, insights

STATIC_DIR = Path(__file__).resolve().parent / "static"

TodayProvider = Union[Callable[[], date], date]


def create_app(
    database_path: Union[str, Path, None] = None,
    today: TodayProvider | None = None,
) -> FastAPI:
    """Build a ready-to-serve application.

    ``database_path`` defaults to the per-user data directory. ``today`` can be
    a date or a zero-argument callable and exists mainly so tests can control
    what "today" means.
    """
    db_path = Path(database_path) if database_path is not None else default_database_path()
    bootstrap = connect(db_path)
    try:
        init_db(bootstrap)
    finally:
        bootstrap.close()

    app = FastAPI(
        title="HabitFlow",
        version=__version__,
        description="A friendly habit tracker API with streaks, check-ins and daily insights.",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.database_path = db_path
    app.state.today = today if today is not None else date.today

    @app.exception_handler(HabitFlowError)
    async def handle_domain_error(request: Request, exc: HabitFlowError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    app.include_router(habits.router)
    app.include_router(checkins.router)
    app.include_router(insights.router)

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html", media_type="text/html")

    @app.get("/favicon.svg", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")

    return app
