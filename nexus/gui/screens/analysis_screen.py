"""Analysis results screen for the DONE workflow."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from nexus.catalog.local_tools import check_tool
from nexus.core.analysis import AnalysisResult
from nexus.core.models import Project
from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.panels.recommendation import RecommendationCard
from nexus.gui.widgets import (
    Banner,
    Card,
    EmptyState,
    caption,
    ghost_button,
    muted,
    primary_button,
    secondary_button,
)


class AnalysisScreen(QWidget):
    back_to_graph = Signal()
    edit_node = Signal(str)
    export_requested = Signal(str)
    rerun_requested = Signal()

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.result: AnalysisResult | None = None
        self.project: Project | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(36, 24, 36, 16)
        header_layout.setSpacing(10)
        titles = QVBoxLayout()
        titles.setSpacing(3)
        eyebrow = QLabel("DONE · LOCAL ANALYSIS")
        eyebrow.setProperty("role", "eyebrow")
        self.title = QLabel("Analysis results")
        self.title.setProperty("role", "title")
        self.subtitle = muted("Run DONE in the graph workspace to produce recommendations.", wrap=True)
        titles.addWidget(eyebrow)
        titles.addWidget(self.title)
        titles.addWidget(self.subtitle)
        header_layout.addLayout(titles, 1)

        self.rerun_button = secondary_button("Run again")
        self.rerun_button.clicked.connect(self.rerun_requested)
        self.json_button = secondary_button("Export JSON", "download")
        self.json_button.setToolTip("Export the latest analysis as JSON (Ctrl+E)")
        self.json_button.clicked.connect(lambda: self.export_requested.emit("json"))
        self.md_button = primary_button("Export Markdown", "download")
        self.md_button.setToolTip("Export the latest analysis as Markdown (Ctrl+Shift+E)")
        self.md_button.clicked.connect(lambda: self.export_requested.emit("markdown"))
        header_layout.addWidget(self.rerun_button, 0, Qt.AlignTop)
        header_layout.addWidget(self.json_button, 0, Qt.AlignTop)
        header_layout.addWidget(self.md_button, 0, Qt.AlignTop)
        root.addWidget(header)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.stack.addWidget(self._build_empty())

        self.content = QWidget()
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(36, 0, 36, 24)
        content_layout.setSpacing(SPACE["md"])

        self.validation_banner = Banner("", "warning")
        content_layout.addWidget(self.validation_banner)

        summary_row = QHBoxLayout()
        summary_row.setSpacing(SPACE["md"])
        self.method_card = self._summary_card("RECOMMENDATION METHOD", "—", "")
        self.count_card = self._summary_card("RECOMMENDATIONS", "0", "across all stages")
        self.issue_card = self._summary_card("VALIDATION", "—", "")
        summary_row.addWidget(self.method_card, 2)
        summary_row.addWidget(self.count_card, 1)
        summary_row.addWidget(self.issue_card, 1)
        content_layout.addLayout(summary_row)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(1)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 12, 0)
        left_layout.setSpacing(6)
        stages_label = QLabel("STAGES")
        stages_label.setProperty("role", "caption")
        left_layout.addWidget(stages_label)
        self.node_list = QListWidget()
        self.node_list.setMinimumWidth(230)
        self.node_list.currentRowChanged.connect(self._show_node)
        left_layout.addWidget(self.node_list, 1)
        left.setMinimumWidth(230)
        left.setMaximumWidth(320)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(14, 0, 0, 0)
        right_layout.setSpacing(SPACE["md"])
        self.node_header = QWidget()
        self.node_header_layout = QVBoxLayout(self.node_header)
        self.node_header_layout.setContentsMargins(0, 0, 0, 0)
        self.node_header_layout.setSpacing(4)
        right_layout.addWidget(self.node_header)

        self.cards_scroll = QScrollArea()
        self.cards_scroll.setWidgetResizable(True)
        self.cards_scroll.setFrameShape(QFrame.NoFrame)
        self.cards_container = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(0, 0, 8, 24)
        self.cards_layout.setSpacing(SPACE["md"])
        self.cards_layout.setSizeConstraint(QLayout.SetMinAndMaxSize)
        self.cards_layout.addStretch(1)
        self.cards_scroll.setWidget(self.cards_container)
        right_layout.addWidget(self.cards_scroll, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        content_layout.addWidget(splitter, 1)
        self.stack.addWidget(self.content)
        self._set_export_enabled(False)

    # -- building blocks -------------------------------------------------
    def _build_empty(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(36, 20, 36, 36)
        layout.addSpacing(30)
        layout.addWidget(
            EmptyState(
                "No analysis yet",
                "Add stages and objectives in the graph workspace, then select DONE. "
                "NEXUS validates the graph locally and recommends curated tools with reasons.",
                icon="analysis",
                action_text="Open graph workspace",
                on_action=lambda: self.back_to_graph.emit(),
            )
        )
        layout.addStretch(1)
        return page

    def _summary_card(self, label: str, value: str, note: str) -> Card:
        card = Card(padding=14)
        card.body().setSpacing(1)
        eyebrow = QLabel(label)
        eyebrow.setProperty("role", "caption")
        value_label = QLabel(value)
        value_label.setStyleSheet(f"color: {COLORS.text}; font-size: 15px; font-weight: 600;")
        value_label.setWordWrap(True)
        note_label = QLabel(note)
        note_label.setProperty("role", "dim")
        note_label.setWordWrap(True)
        card.body().addWidget(eyebrow)
        card.body().addWidget(value_label)
        card.body().addWidget(note_label)
        card.value_label = value_label  # type: ignore[attr-defined]
        card.note_label = note_label  # type: ignore[attr-defined]
        return card

    def _set_export_enabled(self, enabled: bool) -> None:
        self.json_button.setEnabled(enabled)
        self.md_button.setEnabled(enabled)
        self.rerun_button.setEnabled(enabled)

    # -- result loading --------------------------------------------------
    def set_result(self, result: AnalysisResult, project: Project) -> None:
        self.result = result
        self.project = project
        self.stack.setCurrentIndex(1)
        self._set_export_enabled(True)
        self.subtitle.setText(
            f"{project.name} · generated {result.generated_at.replace('T', ' ')} · advisory only"
        )
        self.method_card.value_label.setText(result.method)  # type: ignore[attr-defined]
        self.method_card.note_label.setText(result.semantic_method)  # type: ignore[attr-defined]
        self.count_card.value_label.setText(str(result.recommendation_count))  # type: ignore[attr-defined]
        self.count_card.note_label.setText(f"across {len(result.nodes)} stages")  # type: ignore[attr-defined]
        errors = int(result.validation.get("errors", 0))
        warnings = int(result.validation.get("warnings", 0))
        self.issue_card.value_label.setText(f"{errors} errors · {warnings} warnings")  # type: ignore[attr-defined]
        self.issue_card.note_label.setText("Graph validation")  # type: ignore[attr-defined]

        if errors:
            self.validation_banner.set_message(
                f"Validation found {errors} blocking issue(s). Fix them in the graph and run DONE again.",
                "error",
            )
        elif warnings:
            self.validation_banner.set_message(
                f"Validation passed with {warnings} warning(s). Recommendations are advisory.", "warning"
            )
        else:
            self.validation_banner.set_message("Validation passed with no warnings.", "success")

        self.node_list.blockSignals(True)
        self.node_list.clear()
        for node in result.nodes:
            item = QListWidgetItem(f"{node.node_name}\n{node.category} · {len(node.recommendations)} tools")
            item.setData(Qt.UserRole, node.node_id)
            self.node_list.addItem(item)
        self.node_list.blockSignals(False)
        if self.node_list.count():
            self.node_list.setCurrentRow(0)

    def focus_node(self, node_id: str) -> None:
        for row in range(self.node_list.count()):
            item = self.node_list.item(row)
            if item.data(Qt.UserRole) == node_id:
                self.node_list.setCurrentRow(row)
                return

    def _clear_cards(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def _show_node(self, row: int) -> None:
        if self.result is None or row < 0 or row >= len(self.result.nodes):
            return
        node = self.result.nodes[row]
        self._clear_cards()
        while self.node_header_layout.count():
            item = self.node_header_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

        title_row = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        name = QLabel(node.node_name)
        name.setStyleSheet(f"font-size: 18px; font-weight: 600; color: {COLORS.text};")
        category = caption(f"{node.category} · ATT&CK {', '.join(node.signals.get('techniques', [])) or 'none'}")
        titles.addWidget(name)
        titles.addWidget(category)
        edit = ghost_button("Edit in graph", "arrow-left")
        edit.clicked.connect(lambda: self.edit_node.emit(node.node_id))
        title_row.addLayout(titles, 1)
        title_row.addWidget(edit, 0, Qt.AlignTop)
        header_widget = QWidget()
        header_widget.setLayout(title_row)
        self.node_header_layout.addWidget(header_widget)

        neighbours = int(node.signals.get("neighbours", 0) or 0)
        signal_line = QLabel(
            f"OS {node.signals.get('operating_system', 'any')}   ·   "
            f"environment {node.signals.get('environment') or 'not set'}   ·   "
            f"{neighbours} connected stage{'s' if neighbours != 1 else ''}"
        )
        signal_line.setProperty("role", "mono")
        self.node_header_layout.addWidget(signal_line)

        if not node.recommendations:
            self.cards_layout.addWidget(
                EmptyState(
                    "No tool above the relevance threshold",
                    "Add objectives, a description or ATT&CK techniques to this stage, then run DONE again. "
                    "You can also lower the threshold in Settings.",
                    icon="search",
                )
            )
            self.cards_layout.addStretch(1)
            return

        for rec in node.recommendations:
            tool = self.context.catalog.get(rec.tool_id)
            install = check_tool(tool) if tool is not None else None
            self.cards_layout.addWidget(RecommendationCard(rec, install=install))
        notes = Card(padding=14)
        eyebrow = QLabel("METHOD NOTES")
        eyebrow.setProperty("role", "caption")
        notes.body().addWidget(eyebrow)
        for note in node.notes:
            notes.body().addWidget(muted(f"·  {note}", wrap=True))
        self.cards_layout.addWidget(notes)
        self.cards_layout.addStretch(1)
