"""Report export and history screen."""

from __future__ import annotations

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from nexus.desktop.context import AppContext
from nexus.gui.widgets import (
    Banner,
    Card,
    EmptyState,
    ScrollPage,
    ghost_button,
    muted,
    primary_button,
    secondary_button,
)


class ReportsScreen(ScrollPage):
    export_requested = Signal(str)
    back_to_analysis = Signal()

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context

        widget = QWidget()
        header = QHBoxLayout(widget)
        header.setContentsMargins(0, 0, 0, 0)
        titles = QVBoxLayout()
        titles.setSpacing(3)
        eyebrow = QLabel("REPORTING")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("Reports")
        title.setProperty("role", "title")
        titles.addWidget(eyebrow)
        titles.addWidget(title)
        titles.addWidget(muted("Structured JSON and Markdown exports of the latest analysis."))
        header.addLayout(titles, 1)
        self.view_button = secondary_button("View analysis")
        self.view_button.clicked.connect(self.back_to_analysis)
        header.addWidget(self.view_button)
        self.add(widget)

        self.banner = Banner("", "info")
        self.add(self.banner)

        actions = Card(padding=18)
        actions.body().addWidget(self._section("EXPORT LATEST ANALYSIS"))
        self.summary = QLabel("No analysis available yet.")
        self.summary.setProperty("role", "muted")
        self.summary.setWordWrap(True)
        actions.body().addWidget(self.summary)
        row = QHBoxLayout()
        self.json_button = primary_button("Export JSON", "download")
        self.json_button.setToolTip("Export the latest analysis as JSON (Ctrl+E)")
        self.json_button.clicked.connect(lambda: self.export_requested.emit("json"))
        self.md_button = secondary_button("Export Markdown", "download")
        self.md_button.setToolTip("Export the latest analysis as Markdown (Ctrl+Shift+E)")
        self.md_button.clicked.connect(lambda: self.export_requested.emit("markdown"))
        row.addWidget(self.md_button)
        row.addWidget(self.json_button)
        row.addStretch(1)
        holder = QWidget()
        holder.setLayout(row)
        actions.body().addWidget(holder)
        note = QLabel(
            "Reports list recommendations as advisory planning output. They never imply that a tool was run."
        )
        note.setProperty("role", "dim")
        note.setWordWrap(True)
        actions.body().addWidget(note)
        self.add(actions)

        header_row = QHBoxLayout()
        history_label = QLabel("EXPORT HISTORY")
        history_label.setProperty("role", "caption")
        self.folder_button = ghost_button("Open reports folder", "folder")
        self.folder_button.clicked.connect(self._open_folder)
        header_row.addWidget(history_label)
        header_row.addStretch(1)
        header_row.addWidget(self.folder_button)
        holder = QWidget()
        holder.setLayout(header_row)
        self.add(holder)

        self.history_card = Card(padding=6)
        self.history_body = self.history_card.body()
        self.history_body.setSpacing(0)
        self.add(self.history_card)
        self.content.addStretch(1)

    def _section(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "caption")
        return label

    def _open_folder(self) -> None:
        directory = self.context.paths.data_dir / "reports"
        directory.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))

    def refresh(self) -> None:
        analysis = self.context.last_analysis
        project = self.context.current_project
        # Never offer an export for an analysis that belongs to another project.
        if analysis is not None and (project is None or analysis.project_id != project.id):
            analysis = None
        if analysis is None:
            self.banner.set_message("Run DONE in a project to generate an analysis and export it.", "info")
            self.summary.setText("No analysis available yet.")
            self.json_button.setEnabled(False)
            self.md_button.setEnabled(False)
        else:
            self.banner.set_message(
                f"Latest analysis: {analysis.recommendation_count} recommendations · method {analysis.method}.",
                "success",
            )
            self.summary.setText(
                f"{analysis.project_name} · generated {analysis.generated_at.replace('T', ' ')} · "
                f"{analysis.recommendation_count} recommendations across {len(analysis.nodes)} stages."
            )
            self.json_button.setEnabled(True)
            self.md_button.setEnabled(True)

        while self.history_body.count():
            item = self.history_body.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        reports = self.context.activity.reports()
        if not reports:
            self.history_body.addWidget(
                EmptyState(
                    "No exports yet",
                    "Export a report to see it listed here with its local path.",
                    icon="reports",
                )
            )
            return
        for entry in reports:
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(12, 8, 12, 8)
            fmt = QLabel(str(entry.get("format", "")).upper())
            fmt.setProperty("role", "chip")
            path = QLabel(str(entry.get("path", "")))
            path.setProperty("role", "mono")
            path.setWordWrap(False)
            path.setToolTip(str(entry.get("path", "")))
            stamp = QLabel(str(entry.get("created_at", "")).replace("T", " ")[:16])
            stamp.setProperty("role", "caption")
            open_button = ghost_button("Open")
            open_button.clicked.connect(
                lambda _=False, p=str(entry.get("path", "")): QDesktopServices.openUrl(
                    QUrl.fromLocalFile(p)
                )
            )
            layout.addWidget(fmt)
            layout.addWidget(path, 1)
            layout.addWidget(stamp)
            layout.addWidget(open_button)
            self.history_body.addWidget(row)
