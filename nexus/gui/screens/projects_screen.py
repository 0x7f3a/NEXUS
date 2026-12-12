"""Project management screen."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS
from nexus.gui.widgets import (
    Card,
    EmptyState,
    ScrollPage,
    ghost_button,
    muted,
    primary_button,
    secondary_button,
)


class ProjectsScreen(ScrollPage):
    new_project_requested = Signal()
    import_project_requested = Signal()
    open_project_requested = Signal(str)
    rename_project_requested = Signal(str)
    delete_project_requested = Signal(str)

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(3)
        eyebrow = QLabel("PROJECT LIBRARY")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("Projects")
        title.setProperty("role", "title")
        titles.addWidget(eyebrow)
        titles.addWidget(title)
        titles.addWidget(muted("Assessment plans stored in the local NEXUS database."))
        new_button = primary_button("New project", "plus")
        new_button.clicked.connect(self.new_project_requested)
        import_button = secondary_button("Import project", "folder")
        import_button.setToolTip("Open a portable .nexus.json project file")
        import_button.clicked.connect(self.import_project_requested)
        header.addLayout(titles, 1)
        header.addWidget(import_button, 0, Qt.AlignTop)
        header.addWidget(new_button, 0, Qt.AlignTop)
        holder = QWidget()
        holder.setLayout(header)
        self.add(holder)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter projects by name or description")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._render)
        self.add(self.search)

        self.list_host = QWidget()
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)
        self.add(self.list_host)
        self.content.addStretch(1)

    def refresh(self) -> None:
        self._render()

    def _clear(self) -> None:
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def _render(self) -> None:
        self._clear()
        summaries = self.context.projects.list_summaries()
        query = self.search.text().strip().lower()
        if query:
            summaries = [
                summary
                for summary in summaries
                if query in summary.name.lower() or query in summary.description.lower()
            ]
        if not summaries:
            if query:
                self.list_layout.addWidget(
                    EmptyState(
                        "No matching projects",
                        "Clear the filter to see all projects.",
                        icon="search",
                    )
                )
            else:
                self.list_layout.addWidget(
                    EmptyState(
                        "No projects yet",
                        "Create a project, then add connected assessment stages in the graph workspace.",
                        icon="projects",
                        action_text="Create project",
                        on_action=lambda: self.new_project_requested.emit(),
                    )
                )
            return

        for summary in summaries:
            self.list_layout.addWidget(self._row(summary))

    def _row(self, summary) -> QWidget:
        card = Card(padding=16)
        layout = card.body()
        layout.setSpacing(5)
        top = QHBoxLayout()
        name = QLabel(summary.name)
        name.setStyleSheet(f"color: {COLORS.text}; font-size: 13.5px; font-weight: 600;")
        meta = QLabel(
            f"{summary.nodes} stage{'s' if summary.nodes != 1 else ''} · "
            f"{summary.edges} connection{'s' if summary.edges != 1 else ''}"
        )
        meta.setProperty("role", "caption")
        top.addWidget(name)
        top.addStretch(1)
        top.addWidget(meta)
        layout.addLayout(top)
        if summary.description.strip():
            layout.addWidget(muted(summary.description.strip(), wrap=True))
        bottom = QHBoxLayout()
        stamp = QLabel(f"Modified {summary.modified_display}   ·   ID {summary.id}")
        stamp.setProperty("role", "mono")
        bottom.addWidget(stamp, 1)
        open_button = secondary_button("Open")
        open_button.clicked.connect(lambda: self.open_project_requested.emit(summary.id))
        rename_button = ghost_button("Rename")
        rename_button.clicked.connect(lambda: self.rename_project_requested.emit(summary.id))
        delete_button = ghost_button("Delete")
        delete_button.setProperty("variant", "danger")
        delete_button.setStyleSheet("QPushButton { color: #C7736A; border-color: transparent; }")
        delete_button.clicked.connect(lambda: self.delete_project_requested.emit(summary.id))
        bottom.addWidget(open_button)
        bottom.addWidget(rename_button)
        bottom.addWidget(delete_button)
        layout.addLayout(bottom)
        return card
