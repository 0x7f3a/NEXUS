"""Dialog that lists the NEXUS keyboard shortcuts."""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from nexus.desktop.shortcuts import SHORTCUT_GROUPS
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.widgets import ghost_button


class ShortcutsDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Keyboard shortcuts")
        self.setModal(True)
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 22)
        layout.setSpacing(SPACE["sm"])

        eyebrow = QLabel("NEXUS · REFERENCE")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("Keyboard shortcuts")
        title.setProperty("role", "heading")
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addSpacing(4)

        for group_title, entries in SHORTCUT_GROUPS:
            heading = QLabel(group_title.upper())
            heading.setProperty("role", "caption")
            layout.addWidget(heading)
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(18)
            grid.setVerticalSpacing(2)
            for row, (keys, action) in enumerate(entries):
                key_label = QLabel(keys)
                key_label.setProperty("role", "mono")
                key_label.setStyleSheet(f"color: {COLORS.gold}; font-size: 11px;")
                action_label = QLabel(action)
                action_label.setProperty("role", "muted")
                action_label.setWordWrap(True)
                grid.addWidget(key_label, row, 0)
                grid.addWidget(action_label, row, 1)
            grid.setColumnStretch(1, 1)
            layout.addLayout(grid)
            layout.addSpacing(6)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        close = ghost_button("Close")
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        layout.addLayout(buttons)
