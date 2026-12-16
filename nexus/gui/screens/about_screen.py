"""About NEXUS."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from nexus import APP_DESCRIPTION, APP_NAME, __version__
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.widgets import Card, LogoMark, ScrollPage, ghost_button, muted


class AboutScreen(ScrollPage):
    def __init__(
        self,
        parent: QWidget | None = None,
        on_shortcuts: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        hero = QWidget()
        layout = QHBoxLayout(hero)
        layout.setContentsMargins(0, 12, 0, 12)
        layout.setSpacing(24)
        layout.addWidget(LogoMark(76), 0, Qt.AlignTop)
        titles = QVBoxLayout()
        titles.setSpacing(4)
        eyebrow = QLabel(APP_DESCRIPTION.upper())
        eyebrow.setProperty("role", "eyebrow")
        name = QLabel(APP_NAME)
        name.setStyleSheet("font-size: 30px; font-weight: 600; letter-spacing: 8px;")
        version = QLabel(f"Version {__version__}   ·   Linux only   ·   MIT License")
        version.setProperty("role", "mono")
        titles.addWidget(eyebrow)
        titles.addWidget(name)
        titles.addWidget(version)
        layout.addLayout(titles, 1)
        self.add(hero)

        intro = Card(padding=20)
        intro.body().addWidget(self._heading("Purpose"))
        intro.body().addWidget(
            muted(
                "NEXUS is an open-source desktop platform for authorised security assessment planning. "
                "It turns connected assessment stages into a structured graph, maps MITRE ATT&CK "
                "techniques and recommends documented tools with an explanation for each match.",
                wrap=True,
            )
        )
        intro.body().addWidget(self._heading("Design"))
        intro.body().addWidget(
            muted(
                "The interface follows a Japanese-inspired minimal direction: restrained negative "
                "space, precise alignment, thin borders, and gold used only where it carries meaning. "
                "The emblem traces a hexagonal convergence frame around an N of connected nodes.",
                wrap=True,
            )
        )
        self.add(intro)

        boundary = Card(padding=20)
        boundary.body().addWidget(self._heading("Safety boundary"))
        boundary.body().addWidget(
            muted(
                "NEXUS never executes, installs or configures a recommended tool. It performs no "
                "scanning, exploitation, credential collection or persistence activity. Imported "
                "projects are validated as data and can never run code. Use NEXUS only with explicit "
                "authorisation for the assessed environment.",
                wrap=True,
            )
        )
        boundary.body().addWidget(self._heading("Recommendation method"))
        boundary.body().addWidget(
            muted(
                "Recommendations combine stage category, objectives and description text, operating "
                "system, environment, ATT&CK overlap and graph context. The default is a deterministic "
                "baseline labelled as such in every result. A trained local model can be selected in "
                "Settings and is labelled with its version.",
                wrap=True,
            )
        )
        self.add(boundary)

        meta = Card(padding=20)
        meta.body().addWidget(self._heading("Project"))
        meta.body().addWidget(muted("Developer: 0x7f3a", wrap=True))
        meta.body().addWidget(muted("Application: NEXUS — Attack Path Intelligence Platform", wrap=True))
        meta.body().addWidget(muted("Stack: Python, PySide6, NetworkX, Pydantic, SQLite", wrap=True))
        links = QHBoxLayout()
        repo = ghost_button("GitHub repository", "external")
        repo.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/0x7f3a/NEXUS")))
        attack = ghost_button("MITRE ATT&CK", "external")
        attack.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://attack.mitre.org/")))
        links.addWidget(repo)
        links.addWidget(attack)
        if on_shortcuts is not None:
            shortcuts = ghost_button("Keyboard shortcuts (Ctrl+/)")
            shortcuts.clicked.connect(lambda: on_shortcuts())
            links.addWidget(shortcuts)
        links.addStretch(1)
        holder = QWidget()
        holder.setLayout(links)
        meta.body().addWidget(holder)
        self.add(meta)
        self.content.addStretch(1)

        footer = QLabel("© 2026 0x7f3a · Released under the MIT License")
        footer.setProperty("role", "dim")
        self.add(footer)

    def _heading(self, text: str) -> QLabel:
        label = QLabel(text.upper())
        label.setProperty("role", "caption")
        label.setStyleSheet(f"color: {COLORS.text_muted}; letter-spacing: 1.4px;")
        return label
