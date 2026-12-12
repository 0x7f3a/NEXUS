"""Directed connection item for the NEXUS canvas."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPainterPathStroker, QPen
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPathItem

from nexus.desktop.theme import COLORS
from nexus.gui.graph.nodes import NODE_HEIGHT, NODE_WIDTH, NodeItem


def _border_point(item: NodeItem, towards: QPointF) -> QPointF:
    center = item.center()
    dx = towards.x() - center.x()
    dy = towards.y() - center.y()
    if dx == 0 and dy == 0:
        return center
    half_w, half_h = NODE_WIDTH / 2, NODE_HEIGHT / 2
    scale_x = half_w / abs(dx) if dx else float("inf")
    scale_y = half_h / abs(dy) if dy else float("inf")
    scale = min(scale_x, scale_y)
    return QPointF(center.x() + dx * scale, center.y() + dy * scale)


class EdgeItem(QGraphicsPathItem):
    def __init__(self, edge, source: NodeItem, target: NodeItem, mono_family: str = "Monospace") -> None:
        super().__init__()
        self.edge = edge
        self.source_item = source
        self.target_item = target
        self.mono_family = mono_family
        self._hover = False
        self.setFlags(QGraphicsItem.ItemIsSelectable)
        self.setZValue(1)
        self.setAcceptHoverEvents(True)
        self.setToolTip("Connection · select and press Delete to remove")
        self.update_path()

    def update_path(self) -> None:
        start = _border_point(self.source_item, self.target_item.center())
        end = _border_point(self.target_item, self.source_item.center())
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        length = math.hypot(dx, dy) or 1.0
        # Stop short of the arrow tip so the head sits cleanly on the target border.
        end = QPointF(end.x() - dx / length * 2, end.y() - dy / length * 2)
        bend = min(40.0, max(10.0, abs(dx) * 0.18))
        path = QPainterPath(start)
        path.cubicTo(
            QPointF(start.x() + bend, start.y()),
            QPointF(end.x() - bend, end.y()),
            end,
        )
        self.setPath(path)

    def shape(self) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(14)
        return stroker.createStroke(self.path())

    def hoverEnterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def hoverLeaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def paint(self, painter: QPainter, option, widget=None) -> None:  # noqa: N802
        painter.setRenderHint(QPainter.Antialiasing, True)
        selected = self.isSelected()
        color = QColor(COLORS.gold if selected else (COLORS.text_muted if self._hover else "#4A4A50"))
        pen = QPen(color, 1.6 if selected or self._hover else 1.1)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(self.path())

        end = self.path().pointAtPercent(1.0)
        before = self.path().pointAtPercent(0.96)
        angle = math.atan2(end.y() - before.y(), end.x() - before.x())
        size = 7.0
        left = QPointF(
            end.x() - size * math.cos(angle - math.pi / 6),
            end.y() - size * math.sin(angle - math.pi / 6),
        )
        right = QPointF(
            end.x() - size * math.cos(angle + math.pi / 6),
            end.y() - size * math.sin(angle + math.pi / 6),
        )
        head = QPainterPath(end)
        head.lineTo(left)
        head.lineTo(right)
        head.closeSubpath()
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawPath(head)

        if self.edge.label.strip():
            midpoint = self.path().pointAtPercent(0.5)
            font = QFont(self.mono_family)
            font.setPointSizeF(7.0)
            painter.setFont(font)
            metrics = QFontMetrics(font)
            text = metrics.elidedText(self.edge.label, Qt.ElideRight, 150)
            width = metrics.horizontalAdvance(text) + 10
            rect = QRectF(midpoint.x() - width / 2, midpoint.y() - 8, width, 15)
            painter.setBrush(QColor(COLORS.bg))
            painter.setPen(QPen(QColor(COLORS.border), 1))
            painter.drawRoundedRect(rect, 2, 2)
            painter.setPen(QColor(COLORS.text_muted))
            painter.drawText(rect, Qt.AlignCenter, text)
