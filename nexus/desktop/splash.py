"""Restrained startup splash with the NEXUS identity."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

from nexus import APP_DESCRIPTION, APP_NAME, __version__
from nexus.desktop.branding import render_mark
from nexus.desktop.theme import COLORS, resolve_typography


class SplashScreen(QWidget):
    def __init__(self) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(440, 270)
        self._mark = render_mark(64)
        self._progress = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._advance)
        self._timer.start()

    def _advance(self) -> None:
        self._progress = (self._progress + 0.012) % 1.0
        self.update()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        super().closeEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect())
        painter.fillRect(rect, QColor(COLORS.bg))
        painter.setPen(QPen(QColor(COLORS.border), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(rect.adjusted(0.5, 0.5, -0.5, -0.5))

        painter.drawPixmap(40, 52, self._mark)
        typography = resolve_typography()

        font = QFont(typography.sans)
        font.setPointSizeF(21)
        font.setWeight(QFont.DemiBold)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 6)
        painter.setFont(font)
        painter.setPen(QColor(COLORS.text))
        painter.drawText(QRectF(122, 58, 280, 32), Qt.AlignLeft | Qt.AlignVCenter, APP_NAME)

        font.setPointSizeF(7.6)
        font.setWeight(QFont.Medium)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.8)
        painter.setFont(font)
        painter.setPen(QColor(COLORS.text_muted))
        painter.drawText(QRectF(124, 91, 290, 20), Qt.AlignLeft | Qt.AlignVCenter, APP_DESCRIPTION.upper())

        line_pen = QPen(QColor(COLORS.gold), 1)
        painter.setPen(line_pen)
        painter.drawLine(QPointF(40, 146), QPointF(400, 146))

        font.setPointSizeF(7.4)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        painter.setFont(font)
        painter.setPen(QColor(COLORS.text_dim))
        painter.drawText(QRectF(40, 156, 360, 18), Qt.AlignLeft, f"VERSION {__version__}")
        painter.drawText(QRectF(40, 156, 360, 18), Qt.AlignRight, "LINUX · LOCAL")

        track = QRectF(40, 226, 360, 2)
        painter.fillRect(track, QColor("#26262B"))
        width = 96
        x = 40 + (360 - width) * self._progress
        gradient = QLinearGradient(x, 0, x + width, 0)
        gradient.setColorAt(0.0, QColor(COLORS.gold).darker(160))
        gradient.setColorAt(0.5, QColor(COLORS.gold_pale))
        gradient.setColorAt(1.0, QColor(COLORS.gold).darker(160))
        painter.fillRect(QRectF(x, 226, width, 2), gradient)
        painter.end()
