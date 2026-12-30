"""Allow running the app with ``python -m habitflow``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
