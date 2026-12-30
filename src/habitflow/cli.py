"""Run the HabitFlow web server from the command line."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .app import create_app
from .config import DEFAULT_HOST, DEFAULT_PORT, Settings


def _port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid port: {value!r}") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="habitflow",
        description="Run the HabitFlow habit tracker web application.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--host",
        default=None,
        help=f"Interface to bind (default: $HABITFLOW_HOST or {DEFAULT_HOST}).",
    )
    parser.add_argument(
        "--port",
        type=_port,
        default=None,
        help=f"Port to listen on (default: $HABITFLOW_PORT or {DEFAULT_PORT}).",
    )
    parser.add_argument(
        "--db",
        metavar="PATH",
        default=None,
        help="SQLite database file (default: $HABITFLOW_DB or the user data directory).",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        settings = Settings.from_env()
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    host = args.host or settings.host
    port = args.port or settings.port
    database_path = Path(args.db).expanduser() if args.db else settings.database_path

    import uvicorn

    app = create_app(database_path=database_path)
    display_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    print(
        f"HabitFlow {__version__} is running at http://{display_host}:{port} "
        f"(database: {database_path})",
        flush=True,
    )
    uvicorn.run(app, host=host, port=port, log_level="info")
    return 0
