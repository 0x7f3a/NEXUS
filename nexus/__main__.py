"""Allow ``python -m nexus`` to launch the desktop application."""

from __future__ import annotations

from nexus.desktop.launcher import main

if __name__ == "__main__":  # pragma: no cover - process entry point
    raise SystemExit(main())
