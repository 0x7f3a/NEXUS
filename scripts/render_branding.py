"""Render the NEXUS brand assets from the master SVG (no external tools)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "branding" / "nexus-mark.svg"
TARGETS = [
    (ROOT / "assets" / "branding" / "nexus-icon.png", 256),
    (ROOT / "assets" / "branding" / "nexus-icon-64.png", 64),
]


def main() -> int:
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    app = QGuiApplication(sys.argv)
    renderer = QSvgRenderer(str(SOURCE))
    if not renderer.isValid():
        print(f"cannot read {SOURCE}")
        return 1
    for path, size in TARGETS:
        image = QImage(QSize(size, size), QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        renderer.render(painter)
        painter.end()
        image.save(str(path))
        print(f"wrote {path}")
    app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
