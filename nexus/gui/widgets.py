"""Reusable NEXUS UI components built on the shared design tokens."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from nexus.desktop.theme import COLORS, SIZES, SPACE
from nexus.gui.icons import make_icon, paint_icon


class LogoMark(QWidget):
    """Original NEXUS emblem: hexagonal convergence frame around an N of nodes."""

    def __init__(self, size: int = 32, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def set_size(self, size: int) -> None:
        self._size = size
        self.setFixedSize(size, size)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        scale = self._size / 64.0
        painter.scale(scale, scale)

        outer = QPen(QColor(COLORS.gold), 1.6)
        outer.setJoinStyle(Qt.RoundJoin)
        frame = QPainterPath()
        frame.moveTo(32, 3.5)
        frame.lineTo(58, 18.5)
        frame.lineTo(58, 45.5)
        frame.lineTo(32, 60.5)
        frame.lineTo(6, 45.5)
        frame.lineTo(6, 18.5)
        frame.closeSubpath()
        faded = QColor(COLORS.gold)
        faded.setAlpha(150)
        painter.setPen(QPen(faded, 1.6))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(frame)

        n_pen = QPen(QColor(COLORS.gold_pale), 3.4)
        n_pen.setCapStyle(Qt.SquareCap)
        n_pen.setJoinStyle(Qt.MiterJoin)
        painter.setPen(n_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPolyline([QPointF(20, 46), QPointF(20, 18), QPointF(44, 46), QPointF(44, 18)])

        painter.setPen(QPen(QColor(COLORS.gold), 1.6))
        painter.setBrush(QColor(COLORS.bg))
        painter.drawEllipse(QPointF(32, 32), 2.6, 2.6)
        for x, y in ((17, 15), (41, 15), (17, 43), (41, 43)):
            painter.drawRect(QRectF(x, y, 6, 6))
        painter.end()


class LogoButton(QWidget):
    """The emblem used as the primary navigation toggle."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._hover = False
        self.setFixedSize(SIZES["rail"], SIZES["topbar"] - 4)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Open or close NEXUS navigation")
        self.setAccessibleName("NEXUS navigation")

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if self._hover:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(COLORS.panel))
            painter.drawRoundedRect(QRectF(9, 10, 54, 40), 6, 6)
        size = 34
        x = (self.width() - size) / 2
        y = (self.height() - size) / 2
        painter.translate(x, y)
        scale = size / 64.0
        painter.scale(scale, scale)
        frame = QPainterPath()
        frame.moveTo(32, 3.5)
        frame.lineTo(58, 18.5)
        frame.lineTo(58, 45.5)
        frame.lineTo(32, 60.5)
        frame.lineTo(6, 45.5)
        frame.lineTo(6, 18.5)
        frame.closeSubpath()
        faded = QColor(COLORS.gold_pale if self._hover else COLORS.gold)
        faded.setAlpha(170 if self._hover else 120)
        painter.setPen(QPen(faded, 1.6))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(frame)
        n_pen = QPen(QColor(COLORS.gold_pale), 3.4)
        n_pen.setCapStyle(Qt.SquareCap)
        painter.setPen(n_pen)
        painter.drawPolyline([QPointF(20, 46), QPointF(20, 18), QPointF(44, 46), QPointF(44, 18)])
        painter.setPen(QPen(QColor(COLORS.gold), 1.6))
        painter.setBrush(QColor(COLORS.bg))
        painter.drawEllipse(QPointF(32, 32), 2.6, 2.6)
        for px, py in ((17, 15), (41, 15), (17, 43), (41, 43)):
            painter.drawRect(QRectF(px, py, 6, 6))
        painter.end()


class NavButton(QWidget):
    """Icon navigation row with gold active marker and expandable label."""

    clicked = Signal(str)

    def __init__(self, key: str, title: str, icon: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.key = key
        self.title = title
        self.icon_name = icon
        self.active = False
        self.expanded = True
        self._hover = False
        self.setFixedHeight(40)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(title)
        self.setAccessibleName(title)

    def set_active(self, active: bool) -> None:
        if self.active != active:
            self.active = active
            self.update()

    def set_expanded(self, expanded: bool) -> None:
        if self.expanded != expanded:
            self.expanded = expanded
            self.update()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.key)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        if self._hover or self.active:
            painter.fillRect(self.rect(), QColor("#19181A" if self.active else "#17171A"))
        if self.active:
            painter.fillRect(QRectF(0, 0, 2, self.height()), QColor(COLORS.gold))
        color = COLORS.gold if self.active else (COLORS.text if self._hover else COLORS.text_muted)
        icon_x = (self.width() - 18) / 2 if not self.expanded else 26
        paint_icon(painter, self.icon_name, QRectF(icon_x, 11, 18, 18), color, 1.3)
        if self.expanded:
            painter.setPen(QColor(color))
            font = QFont(self.font())
            font.setPointSizeF(9.5)
            font.setWeight(QFont.Medium)
            painter.setFont(font)
            painter.drawText(QRectF(52, 0, self.width() - 60, self.height()), Qt.AlignVCenter, self.title)
        painter.end()


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, padding: int = SPACE["lg"]) -> None:
        super().__init__(parent)
        self.setProperty("surface", "card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(padding, padding, padding, padding)
        self._layout.setSpacing(SPACE["sm"])
        self._layout.setSizeConstraint(QLayout.SetMinAndMaxSize)

    def body(self) -> QVBoxLayout:
        return self._layout


class MetricTile(Card):
    def __init__(self, label: str, value: str, note: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent, padding=SPACE["lg"])
        self.body().setSpacing(2)
        eyebrow = QLabel(label.upper())
        eyebrow.setProperty("role", "caption")
        self.value_label = QLabel(value)
        self.value_label.setProperty("role", "metric")
        self.note_label = QLabel(note)
        self.note_label.setProperty("role", "dim")
        self.note_label.setWordWrap(True)
        self.body().addWidget(eyebrow)
        self.body().addWidget(self.value_label)
        self.body().addWidget(self.note_label)
        self.setMinimumHeight(106)

    def set_value(self, value: str, note: str | None = None) -> None:
        self.value_label.setText(value)
        if note is not None:
            self.note_label.setText(note)


class EmptyState(QWidget):
    def __init__(
        self,
        title: str,
        body: str,
        icon: str = "graph",
        action_text: str = "",
        on_action: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 40, 0, 24)
        layout.setSpacing(SPACE["sm"])
        layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        glyph = QLabel()
        glyph.setPixmap(make_icon(icon, 28, COLORS.text_dim).pixmap(QSize(28, 28)))
        glyph.setAlignment(Qt.AlignCenter)
        title_label = QLabel(title)
        title_label.setProperty("role", "subheading")
        title_label.setAlignment(Qt.AlignCenter)
        body_label = QLabel(body)
        body_label.setProperty("role", "muted")
        body_label.setAlignment(Qt.AlignCenter)
        body_label.setWordWrap(True)
        body_label.setMaximumWidth(460)
        layout.addWidget(glyph)
        layout.addSpacing(4)
        layout.addWidget(title_label)
        layout.addWidget(body_label)
        if action_text and on_action is not None:
            layout.addSpacing(10)
            button = primary_button(action_text)
            button.setFixedWidth(180)
            button.clicked.connect(lambda: on_action())
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(button)
            row.addStretch(1)
            layout.addLayout(row)


class ScoreBar(QWidget):
    def __init__(self, value: float = 0.0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = max(0.0, min(1.0, value))
        self.setFixedHeight(4)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_value(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#26262B"))
        width = int(self.width() * self._value)
        if width > 0:
            painter.fillRect(QRectF(0, 0, width, self.height()), QColor(COLORS.gold))
        painter.end()


class Banner(QFrame):
    """Inline notice for empty, error and success states."""

    def __init__(self, text: str = "", tone: str = "info", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tone = tone
        self.setProperty("surface", "card")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(10)
        self.icon = QLabel()
        self.icon.setFixedSize(16, 16)
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setProperty("role", "muted")
        layout.addWidget(self.icon, 0, Qt.AlignTop)
        layout.addWidget(self.label, 1)
        self.set_tone(tone)
        self.setVisible(bool(text))

    def set_tone(self, tone: str) -> None:
        self.tone = tone
        color = {"error": "#C7736A", "success": COLORS.ok, "warning": COLORS.gold, "info": COLORS.text_muted}.get(
            tone, COLORS.text_muted
        )
        icon_name = {"error": "warning", "warning": "warning", "success": "check", "info": "about"}[tone]
        self.icon.setPixmap(make_icon(icon_name, 15, color).pixmap(QSize(15, 15)))
        border = {"error": "#5A302C", "success": "#3C4634", "warning": "#4A3F26", "info": COLORS.border}[tone]
        self.setStyleSheet(f"QFrame {{ border-left: 2px solid {color}; border-color: {border}; }}")

    def set_message(self, text: str, tone: str | None = None) -> None:
        self.label.setText(text)
        if tone:
            self.set_tone(tone)
        self.setVisible(bool(text))


def primary_button(text: str, icon: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", "primary")
    button.setCursor(Qt.PointingHandCursor)
    if icon:
        button.setIcon(make_icon(icon, 15, "#14120C"))
        button.setIconSize(QSize(15, 15))
    return button


def secondary_button(text: str, icon: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", "secondary")
    button.setCursor(Qt.PointingHandCursor)
    if icon:
        button.setIcon(make_icon(icon, 15))
        button.setIconSize(QSize(15, 15))
    return button


def ghost_button(text: str, icon: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", "ghost")
    button.setCursor(Qt.PointingHandCursor)
    if icon:
        button.setIcon(make_icon(icon, 15))
        button.setIconSize(QSize(15, 15))
    return button


def tool_button(text: str, icon: str = "", checkable: bool = False) -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", "tool")
    button.setCheckable(checkable)
    button.setCursor(Qt.PointingHandCursor)
    if icon:
        button.setIcon(make_icon(icon, 15))
        button.setIconSize(QSize(15, 15))
    return button


def muted(text: str, wrap: bool = False) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "muted")
    label.setWordWrap(wrap)
    return label


def caption(text: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "caption")
    label.setWordWrap(True)
    return label


def divider() -> QFrame:
    line = QFrame()
    line.setProperty("role", "divider")
    line.setFixedHeight(1)
    line.setStyleSheet(f"background: {COLORS.border}; border: none;")
    return line


class ScrollPage(QScrollArea):
    """Vertical screen container with consistent margins."""

    def __init__(self, parent: QWidget | None = None, margins: tuple[int, int, int, int] = (36, 30, 36, 36)) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        container = QWidget()
        self.content = QVBoxLayout(container)
        self.content.setContentsMargins(*margins)
        self.content.setSpacing(SPACE["lg"])
        self.content.setSizeConstraint(QLayout.SetMinAndMaxSize)
        self.setWidget(container)

    def add(self, widget: QWidget, stretch: int = 0) -> None:
        self.content.addWidget(widget, stretch)
