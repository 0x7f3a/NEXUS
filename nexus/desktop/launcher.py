"""NEXUS desktop launcher.

Running ``nexus`` opens the native PySide6 application. There are no
subcommands: the graphical workspace is the product.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from nexus import APP_DESCRIPTION, APP_NAME, __version__
from nexus.catalog.validator import CatalogError
from nexus.config.settings import default_paths, load_settings

log = logging.getLogger("nexus")


def check_platform(platform_name: str | None = None) -> tuple[bool, str]:
    """NEXUS supports Linux only."""
    name = platform_name or sys.platform
    if name.startswith("linux"):
        return True, ""
    return False, "NEXUS currently supports Linux only."


def setup_logging(log_file: Path, verbose: bool = False) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    root.handlers.clear()
    try:
        handler = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root.addHandler(handler)
    except OSError:
        # A read-only data directory must not prevent start-up.
        pass
    if verbose:
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        root.addHandler(console)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="nexus",
        description=f"{APP_NAME} — {APP_DESCRIPTION} (Linux desktop application)",
    )
    parser.add_argument("--version", action="store_true", help="print the NEXUS version and exit")
    parser.add_argument("--verbose", action="store_true", help="write debug logs to the terminal")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    if args.version:
        print(f"{APP_NAME} {__version__}")
        return 0

    supported, message = check_platform()
    if not supported:
        print(message, file=sys.stderr)
        return 1

    paths = default_paths().ensure()
    settings = load_settings(paths)
    setup_logging(paths.log_file, verbose=args.verbose)
    log.info("starting NEXUS %s on %s", __version__, sys.platform)
    if settings.migration_notice:
        log.info("settings upgraded: %s", settings.migration_notice)

    if not os.environ.get("QT_QPA_PLATFORM"):
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            print(
                "NEXUS needs a graphical session (X11 or Wayland). "
                "Start it from your Linux desktop.",
                file=sys.stderr,
            )
            return 2

    try:
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError as exc:
        print(f"NEXUS is missing its Qt runtime: {exc}", file=sys.stderr)
        print("Install the project with: pip install '.[dev]'", file=sys.stderr)
        return 2

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(f"{APP_NAME} — {APP_DESCRIPTION}")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("0x7f3a")
    app.setDesktopFileName("nexus")

    from nexus.desktop.branding import app_icon
    from nexus.desktop.main_window import MainWindow
    from nexus.desktop.theme import apply_theme

    app.setWindowIcon(app_icon())
    typography = apply_theme(app)

    from nexus.desktop.splash import SplashScreen

    splash = SplashScreen()
    splash.show()
    app.processEvents()

    try:
        from nexus.desktop.context import AppContext

        context = AppContext(settings)
        window = MainWindow(context, typography)
    except CatalogError as exc:
        log.exception("catalog failed to load")
        splash.close()
        QMessageBox.critical(None, "NEXUS could not start", f"The tool catalog is invalid:\n{exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - startup must fail safely
        log.exception("startup failed")
        splash.close()
        QMessageBox.critical(
            None,
            "NEXUS could not start",
            f"An unexpected error stopped start-up:\n{exc}\n\nLog file: {paths.log_file}",
        )
        return 1

    window.show()
    splash.raise_()
    from PySide6.QtCore import QTimer

    QTimer.singleShot(480, splash.close)
    log.info("window shown")
    return app.exec()


if __name__ == "__main__":  # pragma: no cover - process entry point
    raise SystemExit(main())
