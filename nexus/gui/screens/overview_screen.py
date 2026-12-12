"""Overview screen: identity, real statistics, recent work."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.widgets import (
    Card,
    EmptyState,
    LogoMark,
    MetricTile,
    ScrollPage,
    ghost_button,
    muted,
    primary_button,
    secondary_button,
)


class OverviewScreen(ScrollPage):
    new_project_requested = Signal()
    open_project_requested = Signal(str)
    open_projects_requested = Signal()
    open_report_requested = Signal()

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context

        hero = QWidget()
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(0, 8, 0, 8)
        hero_layout.setSpacing(22)
        mark = LogoMark(58)
        hero_layout.addWidget(mark, 0, Qt.AlignTop)
        titles = QVBoxLayout()
        titles.setSpacing(4)
        eyebrow = QLabel("ATTACK PATH INTELLIGENCE PLATFORM")
        eyebrow.setProperty("role", "eyebrow")
        name = QLabel("NEXUS")
        name.setProperty("role", "title")
        name.setStyleSheet("letter-spacing: 8px; font-size: 28px;")
        intro = muted(
            "Plan authorised security assessments as connected stages, map MITRE ATT&CK techniques "
            "and receive explainable tool recommendations. Local, advisory, Linux-native.",
            wrap=True,
        )
        titles.addWidget(eyebrow)
        titles.addWidget(name)
        titles.addWidget(intro)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        new_button = primary_button("New project", "plus")
        new_button.clicked.connect(self.new_project_requested)
        open_button = secondary_button("Open project", "folder")
        open_button.clicked.connect(self.open_projects_requested)
        actions.addWidget(new_button)
        actions.addWidget(open_button)
        actions.addStretch(1)
        titles.addSpacing(8)
        titles.addLayout(actions)
        hero_layout.addLayout(titles, 1)
        self.add(hero)

        stats = QHBoxLayout()
        stats.setSpacing(SPACE["md"])
        self.projects_tile = MetricTile("Projects", "0", "stored locally")
        self.nodes_tile = MetricTile("Stages", "0", "across all projects")
        self.connections_tile = MetricTile("Connections", "0", "graph relationships")
        stats.addWidget(self.projects_tile)
        stats.addWidget(self.nodes_tile)
        stats.addWidget(self.connections_tile)
        stat_widget = QWidget()
        stat_widget.setLayout(stats)
        self.add(stat_widget)

        recent_header = QHBoxLayout()
        recent_title = QLabel("RECENT PROJECTS")
        recent_title.setProperty("role", "caption")
        view_all = ghost_button("View all")
        view_all.clicked.connect(self.open_projects_requested)
        recent_header.addWidget(recent_title)
        recent_header.addStretch(1)
        recent_header.addWidget(view_all)
        header_widget = QWidget()
        header_widget.setLayout(recent_header)
        self.add(header_widget)

        self.recent_card = Card(padding=6)
        self.recent_body = self.recent_card.body()
        self.recent_body.setSpacing(0)
        self.add(self.recent_card)

        activity_header = QLabel("RECENT ACTIVITY")
        activity_header.setProperty("role", "caption")
        self.add(activity_header)
        self.activity_card = Card(padding=6)
        self.activity_body = self.activity_card.body()
        self.activity_body.setSpacing(0)
        self.add(self.activity_card)
        self.content.addStretch(1)

        self.safety = QLabel(
            "NEXUS never installs, starts or executes tools. Every recommendation is a planning aid."
        )
        self.safety.setProperty("role", "dim")
        self.safety.setWordWrap(True)
        self.add(self.safety)

    def refresh(self) -> None:
        totals = self.context.projects.totals()
        self.projects_tile.set_value(str(totals["projects"]))
        self.nodes_tile.set_value(str(totals["nodes"]))
        self.connections_tile.set_value(str(totals["edges"]))

        self._clear(self.recent_body)
        projects = self.context.projects.list_summaries(limit=5)
        if not projects:
            empty = EmptyState(
                "No projects yet",
                "Create a project to start an assessment graph. Projects stay in a local SQLite database.",
                icon="projects",
                action_text="Create first project",
                on_action=lambda: self.new_project_requested.emit(),
            )
            self.recent_body.addWidget(empty)
        else:
            for summary in projects:
                self.recent_body.addWidget(self._project_row(summary))

        self._clear(self.activity_body)
        activity = self.context.activity.recent(limit=8)
        if not activity:
            label = muted("No activity recorded yet. Saving a project and running DONE appear here.")
            label.setContentsMargins(12, 10, 12, 10)
            self.activity_body.addWidget(label)
        else:
            for entry in activity:
                self.activity_body.addWidget(self._activity_row(entry))

    def _clear(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def _project_row(self, summary) -> QWidget:
        row = QWidget()
        row.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 9, 10, 9)
        layout.setSpacing(12)
        titles = QVBoxLayout()
        titles.setSpacing(1)
        name = QLabel(summary.name)
        name.setStyleSheet(f"color: {COLORS.text}; font-weight: 600; font-size: 12px;")
        details = QLabel(
            f"{summary.nodes} stages · {summary.edges} connections · modified {summary.modified_display}"
        )
        details.setProperty("role", "caption")
        titles.addWidget(name)
        titles.addWidget(details)
        open_button = ghost_button("Open")
        open_button.clicked.connect(lambda: self.open_project_requested.emit(summary.id))
        layout.addLayout(titles, 1)
        layout.addWidget(open_button)
        if summary.description.strip():
            name.setToolTip(summary.description.strip())
        return row

    def _activity_row(self, entry: dict[str, str]) -> QWidget:
        row = QWidget()
        row.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)
        kind = entry.get("kind", "")
        badge = QLabel(kind.replace(".", " ").upper())
        badge.setProperty("role", "chip")
        detail = QLabel(entry.get("detail", ""))
        detail.setProperty("role", "muted")
        detail.setWordWrap(False)
        stamp = QLabel(str(entry.get("created_at", "")).replace("T", " ")[:16])
        stamp.setProperty("role", "mono")
        layout.addWidget(badge)
        layout.addWidget(detail, 1)
        layout.addWidget(stamp)
        return row
