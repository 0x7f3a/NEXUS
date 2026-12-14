"""Stage inspector for the graph workspace."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from nexus.core.models import CATEGORY_LABELS, GraphNode, NodeCategory, NodeStatus, Project
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.icons import make_icon
from nexus.gui.widgets import divider, ghost_button, muted, primary_button, tool_button


class NodeEditor(QFrame):
    applied = Signal(str, dict)
    delete_requested = Signal(str)
    add_technique_requested = Signal(str)
    remove_technique_requested = Signal(str, str)
    remove_edge_requested = Signal(str)
    identify_requested = Signal(str)
    close_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.project: Project | None = None
        self.node: GraphNode | None = None
        self._dirty = False
        self.setMinimumWidth(320)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 12, 10)
        header_layout.setSpacing(8)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        eyebrow = QLabel("STAGE INSPECTOR")
        eyebrow.setProperty("role", "eyebrow")
        self.title = QLabel("No stage selected")
        self.title.setProperty("role", "subheading")
        titles.addWidget(eyebrow)
        titles.addWidget(self.title)
        header_layout.addLayout(titles, 1)
        close = ghost_button("", "close")
        close.setToolTip("Close inspector")
        close.setFixedWidth(30)
        close.clicked.connect(self.close_requested)
        header_layout.addWidget(close, 0, Qt.AlignTop)
        outer.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        self.form = QVBoxLayout(content)
        self.form.setContentsMargins(18, 6, 18, 20)
        self.form.setSpacing(SPACE["sm"])
        self.form.setSizeConstraint(QLayout.SetMinAndMaxSize)
        self.scroll.setWidget(content)
        outer.addWidget(self.scroll, 1)

        self.placeholder = QWidget()
        placeholder_layout = QVBoxLayout(self.placeholder)
        placeholder_layout.setContentsMargins(24, 40, 24, 24)
        placeholder_layout.setSpacing(8)
        placeholder_layout.setAlignment(Qt.AlignTop)
        glyph = QLabel()
        glyph.setPixmap(make_icon("graph", 24, COLORS.text_dim).pixmap(24, 24))
        placeholder_layout.addWidget(glyph)
        heading = QLabel("Select a stage")
        heading.setProperty("role", "subheading")
        placeholder_layout.addWidget(heading)
        placeholder_layout.addWidget(
            muted("Click a node on the canvas to edit its category, objectives, ATT&CK techniques and evidence.", wrap=True)
        )
        self.form.addWidget(self.placeholder)

        self.fields = QWidget()
        fields_layout = QVBoxLayout(self.fields)
        fields_layout.setContentsMargins(0, 0, 0, 0)
        fields_layout.setSpacing(SPACE["sm"])

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Stage name")
        self.name_edit.setMaxLength(120)
        fields_layout.addWidget(self._label("NAME"))
        fields_layout.addWidget(self.name_edit)

        row = QHBoxLayout()
        row.setSpacing(8)
        category_box = QVBoxLayout()
        category_box.setSpacing(4)
        category_box.addWidget(self._label("CATEGORY"))
        self.category_combo = QComboBox()
        for category in NodeCategory:
            self.category_combo.addItem(CATEGORY_LABELS[category], category.value)
        category_box.addWidget(self.category_combo)
        status_box = QVBoxLayout()
        status_box.setSpacing(4)
        status_box.addWidget(self._label("STATUS"))
        self.status_combo = QComboBox()
        for status in NodeStatus:
            self.status_combo.addItem(status.value.title(), status.value)
        status_box.addWidget(self.status_combo)
        row.addLayout(category_box, 1)
        row.addLayout(status_box, 1)
        fields_layout.addLayout(row)

        os_row = QHBoxLayout()
        os_row.setSpacing(8)
        os_col = QVBoxLayout()
        os_col.setSpacing(4)
        os_col.addWidget(self._label("OPERATING SYSTEM"))
        self.os_combo = QComboBox()
        self.os_combo.setEditable(True)
        self.os_combo.addItems(["any", "linux", "windows", "macos"])
        os_col.addWidget(self.os_combo)
        env_col = QVBoxLayout()
        env_col.setSpacing(4)
        env_col.addWidget(self._label("ENVIRONMENT"))
        self.environment_edit = QLineEdit()
        self.environment_edit.setPlaceholderText("web application, internal network…")
        env_col.addWidget(self.environment_edit)
        os_row.addLayout(os_col, 1)
        os_row.addLayout(env_col, 1)
        fields_layout.addLayout(os_row)

        fields_layout.addWidget(self._label("DESCRIPTION"))
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("What does this stage assess?")
        self.description_edit.setFixedHeight(74)
        fields_layout.addWidget(self.description_edit)

        fields_layout.addWidget(self._label("OBJECTIVES"))
        self.objectives_edit = QTextEdit()
        self.objectives_edit.setPlaceholderText("What should the assessor achieve? Used for tool matching.")
        self.objectives_edit.setFixedHeight(70)
        fields_layout.addWidget(self.objectives_edit)

        fields_layout.addWidget(divider())
        fields_layout.addWidget(self._label("MITRE ATT&CK TECHNIQUES"))
        self.technique_container = QWidget()
        self.technique_layout = QVBoxLayout(self.technique_container)
        self.technique_layout.setContentsMargins(0, 2, 0, 2)
        self.technique_layout.setSpacing(4)
        fields_layout.addWidget(self.technique_container)
        self.add_technique_button = ghost_button("Add technique", "plus")
        self.add_technique_button.clicked.connect(self._emit_add_technique)
        fields_layout.addWidget(self.add_technique_button)

        fields_layout.addWidget(divider())
        fields_layout.addWidget(self._label("CONNECTIONS"))
        self.relation_container = QWidget()
        self.relation_layout = QVBoxLayout(self.relation_container)
        self.relation_layout.setContentsMargins(0, 2, 0, 2)
        self.relation_layout.setSpacing(4)
        fields_layout.addWidget(self.relation_container)

        fields_layout.addWidget(divider())
        fields_layout.addWidget(self._label("EVIDENCE REFERENCES"))
        self.evidence_edit = QTextEdit()
        self.evidence_edit.setPlaceholderText("Ticket IDs, evidence paths, capture names…")
        self.evidence_edit.setFixedHeight(56)
        fields_layout.addWidget(self.evidence_edit)

        fields_layout.addWidget(self._label("NOTES"))
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Context, constraints, approval notes…")
        self.notes_edit.setFixedHeight(62)
        fields_layout.addWidget(self.notes_edit)

        self.node_id_label = QLabel("")
        self.node_id_label.setProperty("role", "mono")
        fields_layout.addWidget(self.node_id_label)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.apply_button = primary_button("Apply changes")
        self.apply_button.clicked.connect(self._apply)
        self.revert_button = ghost_button("Revert")
        self.revert_button.clicked.connect(self._revert)
        action_row.addWidget(self.apply_button, 1)
        action_row.addWidget(self.revert_button)
        fields_layout.addLayout(action_row)

        self.dirty_label = QLabel("")
        self.dirty_label.setProperty("role", "caption")
        fields_layout.addWidget(self.dirty_label)

        danger_row = QHBoxLayout()
        self.delete_button = ghost_button("Delete stage", "trash")
        self.delete_button.setStyleSheet("QPushButton { color: #C7736A; }")
        self.delete_button.clicked.connect(self._emit_delete)
        danger_row.addStretch(1)
        danger_row.addWidget(self.delete_button)
        fields_layout.addLayout(danger_row)

        self.form.addWidget(self.fields)
        self.fields.setVisible(False)

        for widget in (self.name_edit, self.environment_edit, self.os_combo):
            widget.textChanged.connect(self._mark_dirty) if hasattr(widget, "textChanged") else None
        for widget in (self.description_edit, self.objectives_edit, self.evidence_edit, self.notes_edit):
            widget.textChanged.connect(self._mark_dirty)
        self.category_combo.currentIndexChanged.connect(self._mark_dirty)
        self.status_combo.currentIndexChanged.connect(self._mark_dirty)
        self.os_combo.currentTextChanged.connect(self._mark_dirty)

    # -- helpers ---------------------------------------------------------
    def _label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "caption")
        return label

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def _technique_row(self, technique_id: str, name: str) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 1, 0, 1)
        layout.setSpacing(6)
        identifier = QLabel(technique_id)
        identifier.setProperty("role", "mono")
        identifier.setStyleSheet(f"color: {COLORS.gold};")
        identifier.setFixedWidth(64)
        label = QLabel(name or "Unknown technique")
        label.setProperty("role", "caption")
        label.setToolTip(technique_id)
        remove = tool_button("", "close")
        remove.setFixedSize(22, 22)
        remove.setStyleSheet("QPushButton { padding: 0px; border: none; }")
        remove.setToolTip("Remove association")
        remove.clicked.connect(lambda: self._remove_technique(technique_id))
        layout.addWidget(identifier)
        layout.addWidget(label, 1)
        layout.addWidget(remove)
        return row

    def _remove_technique(self, technique_id: str) -> None:
        if self.node is not None:
            self.remove_technique_requested.emit(self.node.id, technique_id)

    def _emit_add_technique(self) -> None:
        if self.node is not None:
            self.add_technique_requested.emit(self.node.id)

    def _emit_delete(self) -> None:
        if self.node is not None:
            self.delete_requested.emit(self.node.id)

    # -- loading ---------------------------------------------------------
    def set_context(self, project: Project, mitre_lookup=None) -> None:
        self.project = project
        self.mitre_lookup = mitre_lookup

    def load_node(self, node: GraphNode | None) -> None:
        self.node = node
        if node is None:
            self.title.setText("No stage selected")
            self.placeholder.setVisible(True)
            self.fields.setVisible(False)
            self._dirty = False
            return
        self.title.setText(node.display_name)
        self.placeholder.setVisible(False)
        self.fields.setVisible(True)
        self._loading = True
        self.name_edit.setText(node.name)
        index = self.category_combo.findData(node.category.value)
        self.category_combo.setCurrentIndex(max(0, index))
        self.status_combo.setCurrentIndex(max(0, self.status_combo.findData(node.status.value)))
        self.os_combo.setCurrentText(node.operating_system)
        self.environment_edit.setText(node.environment)
        self.description_edit.setPlainText(node.description)
        self.objectives_edit.setPlainText(node.objectives)
        self.evidence_edit.setPlainText(node.evidence)
        self.notes_edit.setPlainText(node.notes)
        self.node_id_label.setText(f"ID  {node.id}   ·   {len(node.techniques)} techniques")
        self._loading = False
        self._dirty = False
        self._update_dirty_label()
        self._reload_techniques()
        self._reload_relations()

    def _reload_techniques(self) -> None:
        self._clear_layout(self.technique_layout)
        if self.node is None:
            return
        if not self.node.techniques:
            self.technique_layout.addWidget(muted("No ATT&CK techniques associated.", wrap=True))
            return
        for technique_id in self.node.techniques:
            name = ""
            if getattr(self, "mitre_lookup", None) is not None:
                technique = self.mitre_lookup.get(technique_id)
                name = technique.name if technique else ""
            self.technique_layout.addWidget(self._technique_row(technique_id, name))

    def _reload_relations(self) -> None:
        self._clear_layout(self.relation_layout)
        if self.node is None or self.project is None:
            return
        edges = self.project.edges_for(self.node.id)
        if not edges:
            self.relation_layout.addWidget(muted("No connections yet. Use Connect in the toolbar.", wrap=True))
            return
        for edge in edges:
            outgoing = edge.source == self.node.id
            other_id = edge.target if outgoing else edge.source
            other = self.project.node(other_id)
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 1, 0, 1)
            layout.setSpacing(6)
            arrow = QLabel("→" if outgoing else "←")
            arrow.setStyleSheet(f"color: {COLORS.gold};")
            label = QLabel(other.display_name if other else "Missing stage")
            label.setProperty("role", "caption")
            remove = tool_button("", "close")
            remove.setFixedSize(22, 22)
            remove.setStyleSheet("QPushButton { padding: 0px; border: none; }")
            remove.setToolTip("Remove connection")
            remove.clicked.connect(lambda _=False, edge_id=edge.id: self.remove_edge_requested.emit(edge_id))
            layout.addWidget(arrow)
            layout.addWidget(label, 1)
            layout.addWidget(remove)
            self.relation_layout.addWidget(row)

    # -- dirty state -----------------------------------------------------
    def _mark_dirty(self) -> None:
        if getattr(self, "_loading", False):
            return
        if self.node is None:
            return
        self._dirty = True
        self._update_dirty_label()

    def _update_dirty_label(self) -> None:
        self.dirty_label.setText("Unapplied changes" if self._dirty else "All changes applied")
        self.dirty_label.setStyleSheet(
            f"color: {COLORS.gold if self._dirty else COLORS.text_dim}; font-size: 10px;"
        )

    def _values(self) -> dict[str, object]:
        return {
            "name": self.name_edit.text().strip(),
            "category": self.category_combo.currentData(),
            "status": self.status_combo.currentData(),
            "operating_system": self.os_combo.currentText().strip() or "any",
            "environment": self.environment_edit.text().strip(),
            "description": self.description_edit.toPlainText().strip(),
            "objectives": self.objectives_edit.toPlainText().strip(),
            "evidence": self.evidence_edit.toPlainText().strip(),
            "notes": self.notes_edit.toPlainText().strip(),
        }

    def _apply(self) -> None:
        if self.node is None:
            return
        # The workspace reloads the node after a successful apply, which clears
        # this flag. A rejected value therefore stays marked as unapplied.
        self.applied.emit(self.node.id, self._values())

    def _revert(self) -> None:
        self.load_node(self.node)

    def has_unsaved(self) -> bool:
        return self._dirty
