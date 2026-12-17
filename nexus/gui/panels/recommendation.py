"""Recommendation card with explainability detail."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from nexus.catalog.local_tools import InstallStatus
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.widgets import Card, ScoreBar, caption, muted, tool_button
from nexus.recommender.engine import Recommendation


def _section(title: str) -> QLabel:
    label = QLabel(title.upper())
    label.setProperty("role", "caption")
    label.setStyleSheet(f"color: {COLORS.text_dim}; letter-spacing: 1.4px; font-size: 9.5px; font-weight: 600;")
    return label


def _bullets(items: list[str], limit: int = 0) -> QLabel:
    shown = items[:limit] if limit else items
    label = QLabel("\n".join(f"·  {item}" for item in shown))
    label.setProperty("role", "muted")
    label.setWordWrap(True)
    return label


class RecommendationCard(Card):
    def __init__(
        self,
        rec: Recommendation,
        parent: QWidget | None = None,
        install: InstallStatus | None = None,
    ) -> None:
        super().__init__(parent, padding=18)
        layout = self.body()
        layout.setSpacing(SPACE["sm"])

        top = QHBoxLayout()
        top.setSpacing(12)
        rank = QLabel(f"{rec.rank:02d}")
        rank.setStyleSheet(f"color: {COLORS.gold}; font-family: 'DejaVu Sans Mono', monospace; font-size: 15px;")
        titles = QVBoxLayout()
        titles.setSpacing(1)
        name = QLabel(rec.name)
        name.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {COLORS.text};")
        category = caption(rec.category)
        titles.addWidget(name)
        titles.addWidget(category)
        score = QLabel(f"{rec.score:.2f}")
        score.setStyleSheet(f"color: {COLORS.gold_pale}; font-size: 15px; font-weight: 600;")
        score_note = QLabel("match")
        score_note.setProperty("role", "dim")
        score_col = QVBoxLayout()
        score_col.setSpacing(0)
        score_col.addWidget(score, 0, Qt.AlignRight)
        score_col.addWidget(score_note, 0, Qt.AlignRight)
        top.addWidget(rank, 0, Qt.AlignTop)
        top.addLayout(titles, 1)
        top.addLayout(score_col)
        layout.addLayout(top)

        layout.addWidget(ScoreBar(rec.score))
        layout.addWidget(muted(rec.description, wrap=True))

        layout.addWidget(_section("Why this tool"))
        layout.addWidget(_bullets(rec.reasons))

        if rec.matched_capabilities:
            layout.addWidget(_section("Matching capabilities"))
            layout.addWidget(_bullets(rec.matched_capabilities))

        if rec.matched_techniques:
            layout.addWidget(_section("ATT&CK overlap"))
            names = [
                f"{item['id']}  {item['name']}".strip() if item["name"] else item["id"]
                for item in rec.matched_techniques
            ]
            technique = QLabel("   ".join(names))
            technique.setProperty("role", "mono")
            technique.setStyleSheet(f"color: {COLORS.gold_muted}; font-size: 10.5px;")
            technique.setWordWrap(True)
            layout.addWidget(technique)

        compatibility = QHBoxLayout()
        compatible = QLabel(
            "Runs on this machine" if rec.platform_compatible else "Not listed for this machine"
        )
        compatible.setStyleSheet(
            f"color: {COLORS.ok if rec.platform_compatible else '#C7736A'}; font-size: 10.5px;"
        )
        compatibility.addWidget(compatible)
        # Unsupported tools already say "Not listed for this machine" above.
        if install is not None and install.state != "unsupported":
            install_label = QLabel(install.short_label)
            install_label.setToolTip(install.label)
            install_label.setStyleSheet(
                f"color: {COLORS.ok if install.installed else COLORS.text_dim}; font-size: 10.5px;"
            )
            compatibility.addWidget(install_label)
        compatibility.addStretch(1)
        alternate_text = QLabel(
            "Alternatives: " + ", ".join(str(item["name"]) for item in rec.alternatives)
            if rec.alternatives
            else "No close alternative"
        )
        alternate_text.setProperty("role", "caption")
        compatibility.addWidget(alternate_text)
        layout.addLayout(compatibility)

        details = QWidget()
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(0, 4, 0, 0)
        details_layout.setSpacing(SPACE["sm"])
        details_layout.addWidget(_section("Prerequisites"))
        details_layout.addWidget(_bullets(rec.prerequisites))
        details_layout.addWidget(_section("Limitations"))
        details_layout.addWidget(_bullets(rec.limitations))
        details.setVisible(False)
        layout.addWidget(details)

        actions = QHBoxLayout()
        toggle = tool_button("Show prerequisites && limitations")
        toggle.setCheckable(True)

        def toggle_details(checked: bool) -> None:
            details.setVisible(checked)
            toggle.setText(
                "Hide prerequisites && limitations"
                if checked
                else "Show prerequisites && limitations"
            )

        toggle.toggled.connect(toggle_details)
        doc = tool_button("Official documentation", "external")
        doc.setIconSize(QSize(12, 12))
        doc.setToolTip(rec.documentation_url)
        doc.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(rec.documentation_url)))
        actions.addWidget(toggle)
        actions.addStretch(1)
        actions.addWidget(doc)
        layout.addLayout(actions)

        self.setStyleSheet(
            f"QFrame[surface='card'] {{ border: 1px solid {COLORS.border}; }}"
            f"QFrame[surface='card']:hover {{ border-color: #3C3A32; }}"
        )
