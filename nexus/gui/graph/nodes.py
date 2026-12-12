"""Graph node item for the NEXUS canvas."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QGraphicsItem, QGraphicsObject

from nexus.desktop.theme import COLORS

NODE_WIDTH = 196.0
NODE_HEIGHT = 84.0


class NodeItem(QGraphicsObject):
    """Rounded stage card: category, name, status and ATT&CK count."""

    def __init__(self, node, mono_family: str) -> None:
        super().__init__()
        self.node = node
        self.mono_family = mono_family
        self.base_font = QFont(QApplication.font())
        self._hover = False
        self._pending = False
        self._press_position = QPointF()
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.OpenHandCursor)
        self.setZValue(2)
        self.setToolTip(f"{node.display_name} · {node.category.label}")

    # -- geometry --------------------------------------------------------
    def boundingRect(self) -> QRectF:  # noqa: N802
        return QRectF(-1, -1, NODE_WIDTH + 2, NODE_HEIGHT + 2)

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, NODE_WIDTH, NODE_HEIGHT), 6, 6)
        return path

    def center(self) -> QPointF:
        return self.scenePos() + QPointF(NODE_WIDTH / 2, NODE_HEIGHT / 2)

    def sync_from_node(self) -> None:
        self.prepareGeometryChange()
        self.setPos(self.node.x, self.node.y)
        self.setToolTip(f"{self.node.display_name} · {self.node.category.label}")
        self.update()

    # -- interaction -----------------------------------------------------
    def hoverEnterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def hoverLeaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self._press_position = self.scenePos()
        self.setCursor(Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self.setCursor(Qt.OpenHandCursor)
        super().mouseReleaseEvent(event)
        if self.scenePos() != self._press_position:
            self.node.x = self.scenePos().x()
            self.node.y = self.scenePos().y()
            scene = self.scene()
            if scene is not None and hasattr(scene, "views"):
                for view in scene.views():
                    change_signal = getattr(view, "node_moved", None)
                    if change_signal is not None:
                        change_signal.emit(self.node.id)

    # -- painting --------------------------------------------------------
    def paint(self, painter: QPainter, option, widget=None) -> None:  # noqa: N802
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(0, 0, NODE_WIDTH, NODE_HEIGHT)
        selected = self.isSelected()
        border = QColor(COLORS.gold) if selected else QColor(
            COLORS.border_strong if self._hover else COLORS.border
        )
        painter.setBrush(QColor("#17171B"))
        painter.setPen(QPen(border, 1.5 if selected else 1.0))
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)

        if self._pending:
            pending_pen = QPen(QColor(COLORS.gold_pale), 1.4, Qt.DashLine)
            painter.setPen(pending_pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(rect.adjusted(-3, -3, 3, 3), 8, 8)

        if selected:
            painter.setPen(QPen(QColor(COLORS.gold), 1.2))
            for x, y, dx, dy in ((0, 6, 0, -6), (0, NODE_HEIGHT - 6, 0, 6),
                                 (NODE_WIDTH, 6, 0, -6), (NODE_WIDTH, NODE_HEIGHT - 6, 0, 6)):
                painter.drawLine(QPointF(x, y), QPointF(x + dx, y + dy))
        elif self._hover:
            painter.fillRect(QRectF(0, 0, 2, NODE_HEIGHT), QColor(COLORS.gold_muted))

        # Category eyebrow
        painter.setPen(QColor(COLORS.gold_muted if not selected else COLORS.gold))
        eyebrow = QFont(self.base_font)
        eyebrow.setPointSizeF(6.9)
        eyebrow.setWeight(QFont.DemiBold)
        eyebrow.setLetterSpacing(QFont.AbsoluteSpacing, 1.1)
        painter.setFont(eyebrow)
        label = self.node.category.label.upper()
        metrics = QFontMetrics(eyebrow)
        painter.drawText(
            QRectF(14, 10, NODE_WIDTH - 28, 14),
            Qt.AlignLeft | Qt.AlignVCenter,
            metrics.elidedText(label, Qt.ElideRight, int(NODE_WIDTH - 28)),
        )

        # Name
        name_font = QFont(self.base_font)
        name_font.setPointSizeF(10.2)
        name_font.setWeight(QFont.DemiBold)
        painter.setFont(name_font)
        painter.setPen(QColor(COLORS.text))
        name_metrics = QFontMetrics(name_font)
        painter.drawText(
            QRectF(14, 26, NODE_WIDTH - 28, 20),
            Qt.AlignLeft | Qt.AlignVCenter,
            name_metrics.elidedText(self.node.display_name, Qt.ElideRight, int(NODE_WIDTH - 28)),
        )

        # Divider
        painter.setPen(QPen(QColor("#26262B"), 1))
        painter.drawLine(QPointF(14, 54), QPointF(NODE_WIDTH - 14, 54))

        # Status
        status_colors = {"draft": COLORS.text_dim, "defined": COLORS.gold_muted, "reviewed": COLORS.ok}
        painter.setBrush(QColor(status_colors.get(self.node.status.value, COLORS.text_dim)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(17, 66), 2.2, 2.2)
        meta_font = QFont(self.base_font)
        meta_font.setPointSizeF(7.6)
        painter.setFont(meta_font)
        painter.setPen(QColor(COLORS.text_muted))
        status_text = self.node.status.value.upper()
        painter.setPen(QColor(COLORS.text_dim))
        painter.drawText(QRectF(24, 59, 86, 14), Qt.AlignLeft | Qt.AlignVCenter, status_text)
        if self.node.techniques:
            meta_text = f"{len(self.node.techniques)} ATT&CK"
            mono = QFont(self.mono_family)
            mono.setPointSizeF(7.0)
            painter.setFont(mono)
        else:
            meta_text = (self.node.operating_system or "any").upper()
        painter.setPen(QColor(COLORS.text_dim))
        painter.drawText(QRectF(104, 58, NODE_WIDTH - 118, 16), Qt.AlignRight | Qt.AlignVCenter, meta_text)
