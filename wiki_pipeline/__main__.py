"""Allow running with `python -m wiki_pipeline`."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
