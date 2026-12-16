"""Graph workspace: canvas, toolbar and stage inspector."""

from __future__ import annotations

from PySide6.QtCore import Signal
from pydantic import ValidationError
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from nexus.core.models import GraphEdge, GraphNode, NodeCategory, NodeStatus, Project
from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS, SIZES
from nexus.gui.dialogs.project_dialogs import confirm, error
from nexus.gui.dialogs.technique_picker import TechniquePickerDialog
from nexus.gui.graph.canvas import GraphCanvas
from nexus.gui.panels.node_editor import NodeEditor
from nexus.gui.widgets import primary_button, secondary_button, tool_button


class WorkspaceScreen(QWidget):
    dirty_changed = Signal(bool)
    done_requested = Signal()
    save_requested = Signal()
    status_message = Signal(str)
    selection_changed = Signal(object)

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.project: Project | None = None
        self._dirty = False
        self._undo: list[str] = []
        self._redo: list[str] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        toolbar = QFrame()
        toolbar.setProperty("surface", "toolbar")
        bar = QHBoxLayout(toolbar)
        bar.setContentsMargins(16, 9, 16, 9)
        bar.setSpacing(6)

        self.add_button = primary_button("Add stage", "plus")
        self.add_button.clicked.connect(self.add_stage)
        self.add_button.setToolTip("Add a new assessment stage to the graph")
        bar.addWidget(self.add_button)

        self.connect_button = tool_button("Connect", "connect", checkable=True)
        self.connect_button.setToolTip("Click two stages to connect them (Esc to cancel)")
        self.connect_button.toggled.connect(self._toggle_connect)
        bar.addWidget(self.connect_button)

        self.delete_button = tool_button("Delete", "trash")
        self.delete_button.setToolTip("Delete the selected stage or connection (Delete)")
        self.delete_button.clicked.connect(self.delete_selection)
        bar.addWidget(self.delete_button)

        bar.addSpacing(10)
        bar.addWidget(self._separator())
        bar.addSpacing(6)

        self.undo_button = tool_button("", "undo")
        self.undo_button.setToolTip("Undo (Ctrl+Z)")
        self.undo_button.clicked.connect(self.undo)
        bar.addWidget(self.undo_button)
        self.redo_button = tool_button("", "redo")
        self.redo_button.setToolTip("Redo (Ctrl+Shift+Z)")
        self.redo_button.clicked.connect(self.redo)
        bar.addWidget(self.redo_button)

        bar.addSpacing(8)
        self.zoom_out_button = tool_button("", "minus")
        self.zoom_out_button.setToolTip("Zoom out")
        self.zoom_out_button.clicked.connect(lambda: self.canvas.zoom_out())
        self.fit_button = tool_button("Fit", "fit")
        self.fit_button.setToolTip("Fit the graph to the view")
        self.fit_button.clicked.connect(lambda: self.canvas.fit_to_view())
        self.zoom_in_button = tool_button("", "plus")
        self.zoom_in_button.setToolTip("Zoom in")
        self.zoom_in_button.clicked.connect(lambda: self.canvas.zoom_in())
        bar.addWidget(self.zoom_out_button)
        bar.addWidget(self.fit_button)
        bar.addWidget(self.zoom_in_button)

        bar.addStretch(1)
        self.save_state = QLabel("Saved")
        self.save_state.setProperty("role", "caption")
        bar.addWidget(self.save_state)
        self.save_button = secondary_button("Save", "save")
        self.save_button.setToolTip("Save project (Ctrl+S)")
        self.save_button.clicked.connect(self.save_requested)
        bar.addWidget(self.save_button)
        self.done_button = primary_button("DONE", "check")
        self.done_button.setToolTip("Validate the graph and generate tool recommendations (F5)")
        self.done_button.setMinimumWidth(112)
        self.done_button.clicked.connect(self._request_analysis)
        bar.addWidget(self.done_button)
        root.addWidget(toolbar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.canvas = GraphCanvas()
        self.canvas.selection_changed.connect(self._on_selection)
        self.canvas.node_moved.connect(self._on_node_moved)
        self.canvas.delete_requested.connect(self._delete_ids)
        self.canvas.connection_requested.connect(self.connect_nodes)
        self.canvas.connect_mode_changed.connect(self._sync_connect_button)
        self.canvas.zoom_changed.connect(self._update_zoom)
        body.addWidget(self.canvas, 1)

        self.inspector = QFrame()
        self.inspector.setProperty("surface", "panel")
        self.inspector.setFixedWidth(SIZES["inspector"])
        inspector_layout = QVBoxLayout(self.inspector)
        inspector_layout.setContentsMargins(0, 0, 0, 0)
        self.editor = NodeEditor()
        self.editor.applied.connect(self.apply_node)
        self.editor.delete_requested.connect(lambda node_id: self._delete_ids([node_id], []))
        self.editor.add_technique_requested.connect(self._add_techniques)
        self.editor.remove_technique_requested.connect(self._remove_technique)
        self.editor.remove_edge_requested.connect(self._remove_edge)
        self.editor.close_requested.connect(self._hide_inspector)
        inspector_layout.addWidget(self.editor)
        body.addWidget(self.inspector)
        root.addLayout(body, 1)

        status = QFrame()
        status.setProperty("surface", "status")
        status_layout = QHBoxLayout(status)
        status_layout.setContentsMargins(16, 4, 16, 4)
        status_layout.setSpacing(14)
        self.count_label = QLabel("0 stages · 0 connections")
        self.count_label.setProperty("role", "caption")
        self.method_label = QLabel("Method: Deterministic baseline")
        self.method_label.setProperty("role", "caption")
        self.hint_label = QLabel("Drag empty canvas to pan · wheel to zoom · Delete to remove")
        self.hint_label.setProperty("role", "dim")
        status_layout.addWidget(self.hint_label, 1)
        status_layout.addWidget(self.count_label)
        status_layout.addWidget(self.method_label)
        self.zoom_label = QLabel("100%")
        self.zoom_label.setProperty("role", "mono")
        status_layout.addWidget(self.zoom_label)
        root.addWidget(status)

        self.canvas.set_mono_font("Monospace")
        self._update_buttons()

    # -- helpers ---------------------------------------------------------
    def _separator(self) -> QFrame:
        line = QFrame()
        line.setFixedSize(1, 20)
        line.setStyleSheet(f"background: {COLORS.border};")
        return line

    def _update_zoom(self, value: float) -> None:
        self.zoom_label.setText(f"{int(value * 100)}%")

    def _update_buttons(self) -> None:
        self.undo_button.setEnabled(bool(self._undo))
        self.redo_button.setEnabled(bool(self._redo))
        self.save_button.setEnabled(self.project is not None)
        self.done_button.setEnabled(self.project is not None)
        self.add_button.setEnabled(self.project is not None)
        self.delete_button.setEnabled(self.project is not None)

    def _mark_dirty(self) -> None:
        if not self._dirty:
            self._dirty = True
            self.dirty_changed.emit(True)
        self.save_state.setText("Unsaved changes")
        self.save_state.setStyleSheet(f"color: {COLORS.gold};")
        self._update_buttons()

    def has_unsaved(self) -> bool:
        return self._dirty

    def mark_saved(self) -> None:
        self._dirty = False
        self.save_state.setText("Saved")
        self.save_state.setStyleSheet(f"color: {COLORS.text_dim};")
        self.dirty_changed.emit(False)

    def _snapshot(self) -> None:
        if self.project is None:
            return
        self._undo.append(self.project.model_dump_json())
        if len(self._undo) > 80:
            self._undo.pop(0)
        self._redo.clear()
        self._update_buttons()

    def _restore(self, payload: str) -> None:
        self.project = Project.model_validate_json(payload)
        self.context.current_project = self.project
        self._reload_canvas()
        self._mark_dirty()

    def _reload_canvas(self) -> None:
        if self.project is None:
            return
        selected = self.canvas.selected_node_id()
        self.canvas.load_project(self.project)
        self.editor.set_context(self.project, self.context.mitre.index)
        self.editor.load_node(self.project.node(selected) if selected else None)
        if selected and self.project.node(selected):
            self.canvas.select_node(selected)
        self._update_counts()
        self._update_buttons()

    def _update_counts(self) -> None:
        if self.project is None:
            self.count_label.setText("0 stages · 0 connections")
            return
        self.count_label.setText(
            f"{len(self.project.nodes)} stages · {len(self.project.edges)} connections"
        )
        analysis = self.context.analysis_for_current_project()
        method = analysis.method if analysis is not None else self.context.settings_method_label
        self.method_label.setText(f"Method: {method}")

    # -- project lifecycle -----------------------------------------------
    def load_project(self, project: Project) -> None:
        self.project = project
        self.context.current_project = project
        self._undo.clear()
        self._redo.clear()
        self.canvas.set_mono_font(self.font().family())
        self.canvas.load_project(project)
        self.editor.set_context(project, self.context.mitre.index)
        self.editor.load_node(None)
        self._dirty = False
        self.save_state.setText("Saved")
        self.save_state.setStyleSheet(f"color: {COLORS.text_dim};")
        self._update_counts()
        self._update_buttons()
        if project.nodes:
            self.canvas.fit_to_view()

    def unload(self) -> None:
        self.project = None
        self._undo.clear()
        self._redo.clear()
        self.canvas.load_project(Project(name="empty"))
        self.editor.load_node(None)
        self._update_counts()
        self._update_buttons()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._update_buttons()
        if self.project is not None and self.project.nodes:
            self.canvas.request_fit(120)

    # -- graph mutations -------------------------------------------------
    def add_stage(self) -> None:
        if self.project is None:
            return
        position = self.canvas.view_center()
        index = len(self.project.nodes) + 1
        candidate = f"Stage {index}"
        while any(node.name == candidate for node in self.project.nodes):
            index += 1
            candidate = f"Stage {index}"
        self._snapshot()
        node = GraphNode(name=candidate, category=NodeCategory.CUSTOM, x=position[0], y=position[1])
        self.project.add_node(node)
        self.canvas.add_node_item(node.id)
        self.editor.load_node(node)
        self._mark_dirty()
        self._update_counts()
        self.status_message.emit(f"Added '{candidate}'.")

    def connect_nodes(self, source: str, target: str) -> None:
        if self.project is None:
            return
        # Check first so a rejected connection does not add an empty undo step.
        if self.project.node(source) is None or self.project.node(target) is None:
            self.status_message.emit("Both stages must exist.")
            return
        if source == target:
            self.status_message.emit("A stage cannot connect to itself.")
            return
        if self.project.is_connected(source, target):
            self.status_message.emit("This connection already exists.")
            return
        self._snapshot()
        try:
            edge = self.project.add_edge(GraphEdge(source=source, target=target))
        except ValueError as exc:
            self.status_message.emit(str(exc).capitalize() + ".")
            return
        self.canvas.add_edge_item(edge.id)
        self._mark_dirty()
        self._update_counts()
        if self.editor.node is not None and self.editor.node.id in (source, target):
            self.editor.load_node(self.editor.node)
        self.status_message.emit("Connection added.")

    def _on_node_moved(self, node_id: str) -> None:
        if self.project is None:
            return
        # Positions are view geometry: keep them, but treat them as a document change.
        self._mark_dirty()

    def delete_selection(self) -> None:
        if self.canvas.scene() is None:
            return
        node_ids = [item.node.id for item in self.canvas.scene().selectedItems() if hasattr(item, "node")]
        edge_ids = [item.edge.id for item in self.canvas.scene().selectedItems() if hasattr(item, "edge") and not hasattr(item, "node")]
        self._delete_ids(node_ids, edge_ids)

    def _delete_ids(self, node_ids: list[str], edge_ids: list[str]) -> None:
        if self.project is None or (not node_ids and not edge_ids):
            return
        if node_ids:
            name = self.project.node(node_ids[0]).display_name if self.project.node(node_ids[0]) else "this stage"
            message = (
                f"Delete '{name}'? Its connections will also be removed."
                if len(node_ids) == 1
                else f"Delete {len(node_ids)} stages and their connections?"
            )
            if not confirm(self, "Delete stage", message):
                return
        self._snapshot()
        for node_id in node_ids:
            self.project.remove_node(node_id)
            self.canvas.remove_node_item(node_id)
        for edge_id in edge_ids:
            self.project.remove_edge(edge_id)
            self.canvas.remove_edge_item(edge_id)
        self.editor.load_node(None)
        self._mark_dirty()
        self._update_counts()
        self.status_message.emit("Selection deleted.")

    def _remove_edge(self, edge_id: str) -> None:
        if self.project is None:
            return
        self._snapshot()
        self.project.remove_edge(edge_id)
        self.canvas.remove_edge_item(edge_id)
        self._mark_dirty()
        self._update_counts()
        if self.editor.node is not None:
            self.editor.load_node(self.editor.node)

    def apply_node(self, node_id: str, values: dict) -> None:
        if self.project is None:
            return
        node = self.project.node(node_id)
        if node is None:
            return
        try:
            category = NodeCategory(values.get("category", node.category.value))
            status = NodeStatus(values.get("status", node.status.value))
        except ValueError:
            category, status = node.category, node.status
        name = str(values.get("name") or "").strip() or "Untitled stage"
        changes = {
            "name": name,
            "category": category,
            "status": status,
            "operating_system": str(values.get("operating_system") or "any"),
            "environment": str(values.get("environment") or ""),
            "description": str(values.get("description") or ""),
            "objectives": str(values.get("objectives") or ""),
            "evidence": str(values.get("evidence") or ""),
            "notes": str(values.get("notes") or ""),
        }
        if all(getattr(node, key) == value for key, value in changes.items()):
            self.status_message.emit("No changes to apply.")
            return
        try:
            GraphNode.model_validate({**node.model_dump(), **changes})
        except ValidationError as exc:
            first = exc.errors()[0] if exc.errors() else {}
            field = ".".join(str(part) for part in first.get("loc", ())) or "value"
            self.status_message.emit(f"Could not update stage: {field} — {first.get('msg', 'invalid value')}.")
            return
        self._snapshot()
        for key, value in changes.items():
            setattr(node, key, value)
        node.touch()
        self.canvas.refresh_node(node.id)
        self.editor.load_node(node)
        self._mark_dirty()
        self.status_message.emit("Stage updated.")

    def _add_techniques(self, node_id: str) -> None:
        if self.project is None:
            return
        node = self.project.node(node_id)
        if node is None:
            return
        dialog = TechniquePickerDialog(self.context.mitre.index, node.techniques, self)
        if dialog.exec() == QDialog.Accepted:
            chosen = [technique for technique in dialog.chosen() if technique not in node.techniques]
            if not chosen:
                return
            self._snapshot()
            node.techniques = [*node.techniques, *chosen]
            node.touch()
            self.canvas.refresh_node(node.id)
            self.editor.load_node(node)
            self._mark_dirty()
            self.status_message.emit(f"Added {len(chosen)} ATT&CK technique(s).")

    def associate_technique(self, node_id: str, technique_id: str) -> None:
        """Add one ATT&CK association (used by the MITRE browser)."""
        if self.project is None:
            return
        node = self.project.node(node_id)
        if node is None:
            return
        if technique_id in node.techniques:
            self.status_message.emit(f"{technique_id} is already associated with this stage.")
            return
        self._snapshot()
        node.techniques = [*node.techniques, technique_id]
        node.touch()
        self.canvas.refresh_node(node.id)
        if self.editor.node is not None and self.editor.node.id == node.id:
            self.editor.load_node(node)
        self._mark_dirty()

    def _remove_technique(self, node_id: str, technique_id: str) -> None:
        if self.project is None:
            return
        node = self.project.node(node_id)
        if node is None or technique_id not in node.techniques:
            return
        self._snapshot()
        node.techniques = [technique for technique in node.techniques if technique != technique_id]
        node.touch()
        self.canvas.refresh_node(node.id)
        self.editor.load_node(node)
        self._mark_dirty()

    # -- selection and view ----------------------------------------------
    def _on_selection(self, selection: object) -> None:
        self.selection_changed.emit(selection)
        if self.project is None:
            return
        if selection is None:
            self.editor.load_node(None)
            return
        if isinstance(selection, tuple):
            self.editor.load_node(None)
            return
        node = self.project.node(str(selection))
        self.editor.load_node(node)

    def _toggle_connect(self, enabled: bool) -> None:
        self.canvas.set_connect_mode(enabled)
        self.status_message.emit(
            "Connect mode: click a source stage, then a target stage." if enabled else "Connect mode off."
        )

    def _sync_connect_button(self, enabled: bool) -> None:
        if self.connect_button.isChecked() != enabled:
            self.connect_button.blockSignals(True)
            self.connect_button.setChecked(enabled)
            self.connect_button.blockSignals(False)

    def _hide_inspector(self) -> None:
        self.inspector.setVisible(False)
        self.editor.load_node(None)

    def show_inspector(self) -> None:
        self.inspector.setVisible(True)

    def select_node(self, node_id: str) -> None:
        self.canvas.select_node(node_id, focus=True)

    def clear_selection(self) -> None:
        self.editor.load_node(None)

    # -- undo / redo -----------------------------------------------------
    def undo(self) -> None:
        if not self._undo or self.project is None:
            return
        self._redo.append(self.project.model_dump_json())
        self._restore(self._undo.pop())
        self.status_message.emit("Undone.")

    def redo(self) -> None:
        if not self._redo or self.project is None:
            return
        self._undo.append(self.project.model_dump_json())
        self._restore(self._redo.pop())
        self.status_message.emit("Redone.")

    # -- DONE ------------------------------------------------------------
    def _request_analysis(self) -> None:
        if self.project is None:
            return
        if not self.project.nodes:
            error(self, "Nothing to analyse", "Add at least one stage before running DONE.")
            return
        blank = [node for node in self.project.nodes if not node.name.strip()]
        if blank:
            error(self, "Stage names required", "Name every stage before running DONE.")
            return
        self.done_requested.emit()

    def set_busy(self, busy: bool, message: str = "") -> None:
        self.done_button.setEnabled(not busy and self.project is not None)
        self.done_button.setText("Analysing…" if busy else "DONE")
        if message:
            self.status_message.emit(message)
