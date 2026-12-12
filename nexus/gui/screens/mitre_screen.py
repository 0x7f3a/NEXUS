"""MITRE ATT&CK technique browser."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLayout,
    QLineEdit,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from nexus.core.models import Project
from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.widgets import Banner, primary_button, muted
from nexus.mitre.models import TACTIC_LABELS, Technique

RESULT_LIMIT = 300


class MitreScreen(QWidget):
    associate_requested = Signal(str)

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.project: Project | None = None
        self.active_node_id: str | None = None
        self.active_node_name = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(36, 24, 36, 24)
        root.setSpacing(SPACE["md"])

        titles = QVBoxLayout()
        titles.setSpacing(2)
        eyebrow = QLabel("KNOWLEDGE BASE")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("MITRE ATT&CK")
        title.setProperty("role", "title")
        self.status = muted("")
        titles.addWidget(eyebrow)
        titles.addWidget(title)
        titles.addWidget(self.status)
        root.addLayout(titles)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search technique ID, name or description")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._render_table)
        self.tactic = QComboBox()
        self.tactic.addItem("All tactics", "")
        for tactic in context.mitre.index.tactics():
            self.tactic.addItem(TACTIC_LABELS.get(tactic, tactic.replace("-", " ").title()), tactic)
        self.tactic.currentIndexChanged.connect(self._render_table)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.tactic, 0)
        root.addLayout(filters)

        self.banner = Banner("", "info")
        root.addWidget(self.banner)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(1)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["ID", "TECHNIQUE", "TACTIC"])
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setMinimumWidth(420)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.setMinimumWidth(380)
        self.table.currentCellChanged.connect(self._show_selected)
        splitter.addWidget(self.table)

        detail_host = QWidget()
        detail_host.setMinimumWidth(380)
        detail_layout = QVBoxLayout(detail_host)
        detail_layout.setContentsMargins(16, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.detail = QWidget()
        self.detail_layout = QVBoxLayout(self.detail)
        self.detail_layout.setContentsMargins(0, 0, 10, 16)
        self.detail_layout.setSpacing(SPACE["md"])
        self.detail_layout.setSizeConstraint(QLayout.SetMinAndMaxSize)
        self.scroll.setWidget(self.detail)
        detail_layout.addWidget(self.scroll)
        splitter.addWidget(detail_host)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([720, 420])
        root.addWidget(splitter, 1)

        self._techniques: list[Technique] = []
        self._render_table()
        self.refresh_associations()

    # -- data ------------------------------------------------------------
    def set_project(self, project: Project | None, active_node_id: str | None = None) -> None:
        self.project = project
        self.active_node_id = active_node_id
        if project is not None and active_node_id:
            node = project.node(active_node_id)
            self.active_node_name = node.display_name if node else ""
        else:
            self.active_node_name = ""
        self._update_banner()
        self.refresh_associations()
        self._show_selected(self.table.currentRow(), 0, -1, -1)

    def refresh_associations(self) -> None:
        index = self.context.mitre.index
        self.status.setText(
            f"{len(index.techniques)} enterprise techniques · {self.context.mitre.source} snapshot · "
            "local and offline-capable"
        )
        if self.project is not None and self._techniques:
            self._show_selected(self.table.currentRow(), 0, -1, -1)

    def _update_banner(self) -> None:
        if self.project is None:
            self.banner.set_message("Open a project and select a stage to associate techniques.", "info")
        elif not self.active_node_id:
            self.banner.set_message("Select a stage in the graph workspace to associate a technique.", "info")
        else:
            self.banner.set_message(
                f"Techniques will be added to the selected stage: {self.active_node_name}.", "success"
            )

    def _render_table(self) -> None:
        results = self.context.mitre.index.search(self.search.text(), self.tactic.currentData() or "")
        self._techniques = results[:RESULT_LIMIT]
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for technique in self._techniques:
            row = self.table.rowCount()
            self.table.insertRow(row)
            id_item = QTableWidgetItem(technique.id)
            id_item.setForeground(Qt.GlobalColor.yellow)
            name_item = QTableWidgetItem(technique.name)
            tactic_item = QTableWidgetItem(", ".join(technique.tactic_labels) or "—")
            id_item.setData(Qt.UserRole, technique.id)
            self.table.setItem(row, 0, id_item)
            self.table.setItem(row, 1, name_item)
            self.table.setItem(row, 2, tactic_item)
        self.table.blockSignals(False)
        if results:
            self.table.selectRow(0)
            self._show_selected(0, 0, -1, -1)
        else:
            self._clear_detail()
            self.detail_layout.addWidget(muted("No techniques match this filter.", wrap=True))

    def _clear_detail(self) -> None:
        while self.detail_layout.count():
            item = self.detail_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def _show_selected(self, row: int, column: int = 0, previous_row: int = -1, previous_column: int = -1) -> None:
        if row < 0 or row >= len(self._techniques):
            return
        technique = self._techniques[row]
        self._clear_detail()

        id_label = QLabel(technique.id)
        id_label.setProperty("role", "mono")
        id_label.setStyleSheet(f"color: {COLORS.gold}; font-size: 12px; letter-spacing: 1px;")
        name = QLabel(technique.name)
        name.setStyleSheet(f"font-size: 19px; font-weight: 600; color: {COLORS.text};")
        name.setWordWrap(True)
        self.detail_layout.addWidget(id_label)
        self.detail_layout.addWidget(name)

        tactics = QHBoxLayout()
        tactics.setSpacing(6)
        for tactic in technique.tactic_labels:
            chip = QLabel(tactic)
            chip.setProperty("role", "chip")
            tactics.addWidget(chip)
        tactics.addStretch(1)
        tactic_holder = QWidget()
        tactic_holder.setLayout(tactics)
        self.detail_layout.addWidget(tactic_holder)

        description = QLabel(technique.description or "No description in the local snapshot.")
        description.setProperty("role", "muted")
        description.setWordWrap(True)
        description.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.detail_layout.addWidget(description)

        actions = QHBoxLayout()
        doc = primary_button("Official page", "external")
        doc.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(technique.url)))
        associate = primary_button("Associate with stage", "plus")
        associate.setEnabled(bool(self.active_node_id))
        associate.setToolTip(
            f"Add {technique.id} to {self.active_node_name}"
            if self.active_node_id
            else "Select a stage in the graph workspace first"
        )
        associate.clicked.connect(lambda: self.associate_requested.emit(technique.id))
        actions.addWidget(associate)
        actions.addWidget(doc)
        actions.addStretch(1)
        action_holder = QWidget()
        action_holder.setLayout(actions)
        self.detail_layout.addWidget(action_holder)

        associated: list[str] = []
        if self.project is not None:
            associated = [
                node.display_name for node in self.project.nodes if technique.id in node.techniques
            ]
        associated_label = QLabel("ASSOCIATED STAGES")
        associated_label.setProperty("role", "caption")
        self.detail_layout.addWidget(associated_label)
        if associated:
            text = QLabel("\n".join(f"·  {name}" for name in associated))
            text.setProperty("role", "muted")
            text.setWordWrap(True)
            self.detail_layout.addWidget(text)
        else:
            self.detail_layout.addWidget(muted("Not associated with any stage in this project."))
        self.detail_layout.addStretch(1)
