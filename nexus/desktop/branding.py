"""Locate and load the NEXUS brand assets."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer

from nexus.desktop.theme import COLORS
from nexus.gui.icons import icon_pixmap

MARK = "nexus-mark.svg"
ICON = "nexus-icon.png"


def asset_dir() -> Path | None:
    env = os.environ.get("NEXUS_ASSETS", "").strip()
    candidates = []
    if env:
        candidates.append(Path(env).expanduser())
    here = Path(__file__).resolve()
    candidates += [
        here.parents[2] / "assets" / "branding",
        Path.cwd() / "assets" / "branding",
    ]
    for candidate in candidates:
        if (candidate / MARK).exists():
            return candidate
    return None


def render_mark(size: int) -> QPixmap:
    """Render the SVG mark, or a drawn fallback if the asset is missing."""
    directory = asset_dir()
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    if directory is not None:
        renderer = QSvgRenderer(str(directory / MARK))
        if renderer.isValid():
            from PySide6.QtGui import QPainter

            painter = QPainter(pixmap)
            renderer.render(painter)
            painter.end()
            return pixmap
    pixmap = icon_pixmap("distribution", size, COLORS.gold, 1.2)
    return pixmap


def app_icon() -> QIcon:
    directory = asset_dir()
    icon = QIcon()
    if directory is not None:
        for name, size in ((ICON, 256), ("nexus-icon-64.png", 64)):
            path = directory / name
            if path.exists():
                icon.addFile(str(path), QSize(size, size))
    if icon.isNull():
        for size in (16, 24, 32, 64, 128, 256):
            icon.addPixmap(render_mark(size))
    return icon
