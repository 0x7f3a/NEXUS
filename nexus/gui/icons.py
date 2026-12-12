"""Minimal geometric line icons drawn with QPainter (no external icon set)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

GRID = 24.0


def icon_path(name: str) -> QPainterPath:
    path = QPainterPath()
    if name == "overview":
        for x, y in ((4, 4), (13, 4), (4, 13), (13, 13)):
            path.addRoundedRect(QRectF(x, y, 7, 7), 1.2, 1.2)
    elif name == "projects":
        path.addRoundedRect(QRectF(4, 6, 16, 14), 1.5, 1.5)
        path.moveTo(4, 10)
        path.lineTo(20, 10)
        path.moveTo(8, 3.5)
        path.lineTo(16, 3.5)
    elif name == "graph":
        path.addEllipse(QPointF(6, 6), 2.4, 2.4)
        path.addEllipse(QPointF(18, 9), 2.4, 2.4)
        path.addEllipse(QPointF(9, 18), 2.4, 2.4)
        path.moveTo(8.2, 7.2)
        path.lineTo(15.7, 8.6)
        path.moveTo(7.2, 8.3)
        path.lineTo(8.4, 15.7)
        path.moveTo(17.2, 11.2)
        path.lineTo(10.6, 16.6)
    elif name == "mitre":
        for x in (4, 10.5, 17):
            for y in (4, 10.5, 17):
                path.addEllipse(QPointF(x, y), 1.3, 1.3)
        path.addRect(QRectF(8.2, 8.2, 7.6, 7.6))
    elif name == "catalog":
        path.addRoundedRect(QRectF(4, 4, 7, 7), 1, 1)
        path.addRoundedRect(QRectF(13, 4, 7, 7), 1, 1)
        path.addRoundedRect(QRectF(4, 13, 7, 7), 1, 1)
        path.moveTo(14, 16.5)
        path.lineTo(20, 16.5)
        path.moveTo(17, 13.5)
        path.lineTo(17, 19.5)
    elif name == "analysis":
        path.moveTo(4, 19)
        path.lineTo(4, 5)
        path.moveTo(4, 19)
        path.lineTo(20, 19)
        path.moveTo(7, 15)
        path.lineTo(11, 10)
        path.lineTo(14, 13)
        path.lineTo(19, 6)
    elif name == "reports":
        path.addRoundedRect(QRectF(5, 3, 14, 18), 1.5, 1.5)
        for y in (8, 12, 16):
            path.moveTo(8.5, y)
            path.lineTo(15.5, y)
    elif name == "settings":
        for y, knob_x in ((6, 15), (12, 9), (18, 16)):
            path.moveTo(4, y)
            path.lineTo(20, y)
            path.addEllipse(QPointF(knob_x, y), 2, 2)
    elif name == "about":
        path.addEllipse(QPointF(12, 12), 8.5, 8.5)
        path.moveTo(12, 10.5)
        path.lineTo(12, 17)
        path.moveTo(12, 7.2)
        path.lineTo(12, 7.3)
    elif name == "plus":
        path.moveTo(12, 5)
        path.lineTo(12, 19)
        path.moveTo(5, 12)
        path.lineTo(19, 12)
    elif name == "minus":
        path.moveTo(5, 12)
        path.lineTo(19, 12)
    elif name == "connect":
        path.addEllipse(QPointF(6, 18), 2.3, 2.3)
        path.addEllipse(QPointF(18, 6), 2.3, 2.3)
        path.moveTo(7.6, 16.4)
        path.lineTo(16.4, 7.6)
    elif name == "trash":
        path.addRoundedRect(QRectF(7, 7, 10, 13), 1, 1)
        path.moveTo(4.5, 7)
        path.lineTo(19.5, 7)
        path.moveTo(9.5, 4.5)
        path.lineTo(14.5, 4.5)
        path.moveTo(10.5, 10.5)
        path.lineTo(10.5, 16.5)
        path.moveTo(13.5, 10.5)
        path.lineTo(13.5, 16.5)
    elif name == "undo":
        path.moveTo(5, 9)
        path.lineTo(10, 9)
        path.arcMoveTo(QRectF(5, 4, 14, 14), 90)
        path.arcTo(QRectF(5, 4, 14, 14), 90, 250)
    elif name == "redo":
        path.moveTo(19, 9)
        path.lineTo(14, 9)
        path.arcMoveTo(QRectF(5, 4, 14, 14), 90)
        path.arcTo(QRectF(5, 4, 14, 14), 90, -250)
    elif name == "fit":
        for x, y, dx, dy in ((4, 9, 0, -5), (4, 15, 0, 5), (20, 9, 0, -5), (20, 15, 0, 5)):
            path.moveTo(x, y)
            path.lineTo(x, y + dy)
        path.moveTo(4, 4)
        path.lineTo(9, 4)
        path.moveTo(4, 20)
        path.lineTo(9, 20)
        path.moveTo(20, 4)
        path.lineTo(15, 4)
        path.moveTo(20, 20)
        path.lineTo(15, 20)
    elif name == "save":
        path.addRoundedRect(QRectF(4, 4, 16, 16), 1.5, 1.5)
        path.addRect(QRectF(8, 4, 8, 6))
        path.addRect(QRectF(7.5, 13.5, 9, 6.5))
    elif name == "check":
        path.moveTo(5, 12.5)
        path.lineTo(10, 17.5)
        path.lineTo(19.5, 6.5)
    elif name == "search":
        path.addEllipse(QPointF(10.5, 10.5), 6, 6)
        path.moveTo(15, 15)
        path.lineTo(20, 20)
    elif name == "close":
        path.moveTo(6, 6)
        path.lineTo(18, 18)
        path.moveTo(18, 6)
        path.lineTo(6, 18)
    elif name == "refresh":
        path.arcMoveTo(QRectF(5, 5, 14, 14), 30)
        path.arcTo(QRectF(5, 5, 14, 14), 30, 300)
        path.moveTo(17, 4)
        path.lineTo(17, 8)
        path.lineTo(13, 8)
    elif name == "external":
        path.addRoundedRect(QRectF(4, 9, 11, 11), 1.2, 1.2)
        path.moveTo(13, 4)
        path.lineTo(20, 4)
        path.lineTo(20, 11)
        path.moveTo(20, 4)
        path.lineTo(11, 13)
    elif name == "folder":
        path.moveTo(3.5, 7)
        path.lineTo(10, 7)
        path.lineTo(12, 9.5)
        path.lineTo(20.5, 9.5)
        path.lineTo(20.5, 18.5)
        path.lineTo(3.5, 18.5)
        path.closeSubpath()
    elif name == "warning":
        path.moveTo(12, 4)
        path.lineTo(21, 19.5)
        path.lineTo(3, 19.5)
        path.closeSubpath()
        path.moveTo(12, 9.5)
        path.lineTo(12, 14)
        path.moveTo(12, 16.5)
        path.lineTo(12, 16.6)
    elif name == "arrow-left":
        path.moveTo(19, 12)
        path.lineTo(5, 12)
        path.moveTo(10, 7)
        path.lineTo(5, 12)
        path.lineTo(10, 17)
    elif name == "download":
        path.moveTo(12, 4)
        path.lineTo(12, 15)
        path.moveTo(7.5, 11)
        path.lineTo(12, 15.5)
        path.lineTo(16.5, 11)
        path.moveTo(5, 19.5)
        path.lineTo(19, 19.5)
    elif name == "distribution":
        path.moveTo(12, 3.5)
        path.lineTo(12, 10)
        path.moveTo(12, 10)
        path.lineTo(5, 15)
        path.moveTo(12, 10)
        path.lineTo(19, 15)
        path.addEllipse(QPointF(12, 10), 1.8, 1.8)
        path.addEllipse(QPointF(5, 17), 2, 2)
        path.addEllipse(QPointF(19, 17), 2, 2)
    else:
        path.addEllipse(QPointF(12, 12), 8, 8)
    return path


def paint_icon(painter: QPainter, name: str, rect: QRectF, color: str, width: float = 1.4) -> None:
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.translate(rect.topLeft())
    scale = min(rect.width(), rect.height()) / GRID
    painter.scale(scale, scale)
    pen = QPen(QColor(color), width / max(scale, 0.001))
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(icon_path(name))
    painter.restore()


def icon_pixmap(name: str, size: int, color: str, width: float = 1.4) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    paint_icon(painter, name, QRectF(0, 0, size, size), color, width)
    painter.end()
    return pixmap


def make_icon(name: str, size: int = 18, color: str = "#A09F9A") -> QIcon:
    icon = QIcon()
    icon.addPixmap(icon_pixmap(name, size, color), QIcon.Normal, QIcon.Off)
    icon.addPixmap(icon_pixmap(name, size, "#E8E6E0"), QIcon.Normal, QIcon.On)
    return icon
