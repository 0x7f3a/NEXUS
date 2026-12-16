"""Left navigation rail driven by the NEXUS emblem."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QParallelAnimationGroup, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from nexus import __version__
from nexus.desktop.shortcuts import NAV_HINTS
from nexus.desktop.theme import COLORS, SIZES
from nexus.gui.widgets import LogoButton, NavButton

NAV_ITEMS = [
    ("overview", "Overview", "overview"),
    ("projects", "Projects", "projects"),
    ("workspace", "Graph workspace", "graph"),
    ("mitre", "MITRE ATT&CK", "mitre"),
    ("catalog", "Tool catalog", "catalog"),
    ("analysis", "Analysis results", "analysis"),
    ("reports", "Reports", "reports"),
    ("settings", "Settings", "settings"),
    ("about", "About NEXUS", "about"),
]


class NavigationRail(QFrame):
    navigate = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Rail")
        self.setFixedWidth(SIZES["rail"])
        self.expanded = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 8)
        layout.setSpacing(2)

        self.logo = LogoButton()
        self.logo.clicked.connect(self.toggle)
        layout.addWidget(self.logo, 0, Qt.AlignHCenter)
        layout.addSpacing(6)

        self.buttons: dict[str, NavButton] = {}
        for key, title, icon in NAV_ITEMS:
            button = NavButton(key, title, icon)
            hint = NAV_HINTS.get(key)
            if hint:
                button.setToolTip(f"{title} ({hint})")
            button.set_expanded(False)
            button.clicked.connect(self.navigate)
            layout.addWidget(button)
            self.buttons[key] = button
            if key == "workspace":
                layout.addSpacing(4)

        layout.addStretch(1)
        self.version = QLabel(f"v{__version__}")
        self.version.setProperty("role", "mono")
        self.version.setAlignment(Qt.AlignCenter)
        self.version.setVisible(False)
        layout.addWidget(self.version)

        self._animations: list[QPropertyAnimation] = []
        self._animation = QParallelAnimationGroup(self)
        for prop in (b"minimumWidth", b"maximumWidth"):
            animation = QPropertyAnimation(self, prop, self)
            animation.setDuration(170)
            animation.setEasingCurve(QEasingCurve.OutCubic)
            self._animations.append(animation)
            self._animation.addAnimation(animation)
        self._animation.finished.connect(self._apply_label_state)

    def toggle(self) -> None:
        self.set_expanded(not self.expanded)

    def set_expanded(self, expanded: bool) -> None:
        if self.expanded == expanded:
            return
        self.expanded = expanded
        target = SIZES["rail_open"] if expanded else SIZES["rail"]
        if not expanded:
            for button in self.buttons.values():
                button.set_expanded(False)
            self.version.setVisible(False)
        self._animation.stop()
        start = self.width()
        for animation in self._animations:
            animation.setStartValue(start)
            animation.setEndValue(target)
        self._animation.start()

    def _apply_label_state(self) -> None:
        for button in self.buttons.values():
            button.set_expanded(self.expanded)
        self.version.setVisible(self.expanded)

    def set_active(self, key: str) -> None:
        for name, button in self.buttons.items():
            button.set_active(name == key)

    def set_workspace_enabled(self, enabled: bool) -> None:
        self.buttons["workspace"].setEnabled(enabled)
        hint = NAV_HINTS.get("workspace", "")
        label = f"Graph workspace ({hint})" if hint else "Graph workspace"
        self.buttons["workspace"].setToolTip(
            label if enabled else "Open or create a project first"
        )
