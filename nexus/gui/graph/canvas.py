"""Native Qt Graphics View canvas for the NEXUS graph workspace."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QGraphicsScene,
    QGraphicsView,
    QMessageBox,
    QWidget,
)

from nexus.core.graph_engine import GraphEngine
from nexus.core.models import Project
from nexus.desktop.theme import COLORS
from nexus.gui.graph.edges import EdgeItem
from nexus.gui.graph.nodes import NODE_HEIGHT, NODE_WIDTH, NodeItem


class GraphCanvas(QGraphicsView):
    """Interactive graph canvas: select, move, connect, zoom and pan."""

    selection_changed = Signal(object)  # node id or a tuple (kind, id) for edges
    node_moved = Signal(str)
    delete_requested = Signal(list, list)
    connection_requested = Signal(str, str)
    connect_mode_changed = Signal(bool)
    zoom_changed = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("GraphCanvas")
        self.setScene(QGraphicsScene(self))
        self.scene().setSceneRect(-6000, -6000, 12000, 12000)
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setRenderHint(QPainter.TextAntialiasing, True)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumSize(420, 320)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("background: #0B0B0C; border: none;")

        self.project: Project | None = None
        self.node_items: dict[str, NodeItem] = {}
        self.edge_items: dict[str, EdgeItem] = {}
        self.connect_mode = False
        self._pending_source: str | None = None
        self._panning = False
        self._pan_start = QPoint()
        self._mono = "Monospace"
        self._fit_pending = False
        self.scene().selectionChanged.connect(self._emit_selection)

    # -- configuration ---------------------------------------------------
    def set_mono_font(self, family: str) -> None:
        self._mono = family
        for item in self.node_items.values():
            item.mono_family = family
            item.update()
        for item in self.edge_items.values():
            item.mono_family = family
            item.update()

    # -- project loading -------------------------------------------------
    def load_project(self, project: Project) -> None:
        self.project = project
        self.scene().clear()
        self.node_items.clear()
        self.edge_items.clear()
        self._pending_source = None
        geometry_missing = all(node.x == 0 and node.y == 0 for node in project.nodes)
        if geometry_missing and project.nodes:
            self.auto_layout(project)

        for node in project.nodes:
            item = NodeItem(node, self._mono)
            item.setPos(node.x, node.y)
            self.scene().addItem(item)
            self.node_items[node.id] = item
        for edge in project.edges:
            self._create_edge_item(edge.id)
        if project.nodes:
            self.request_fit()
        else:
            self.resetTransform()

    def request_fit(self, delay_ms: int = 60) -> None:
        """Fit after the view has a real size (it may still be hidden on load)."""
        self._fit_pending = True
        QTimer.singleShot(delay_ms, self._deferred_fit)

    def _deferred_fit(self) -> None:
        if not self._fit_pending:
            return
        self._fit_pending = False
        self.fit_to_view()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.project is not None and self.node_items:
            self.request_fit(120)

    def auto_layout(self, project: Project) -> None:
        engine = GraphEngine(project)
        depths = engine.depth_by_node()
        columns: dict[int, list] = {}
        for node in project.nodes:
            columns.setdefault(depths.get(node.id, 0), []).append(node)
        x_gap = NODE_WIDTH + 96
        y_gap = NODE_HEIGHT + 62
        for depth, nodes in sorted(columns.items()):
            offset = -(len(nodes) - 1) * y_gap / 2
            for index, node in enumerate(nodes):
                node.x = depth * x_gap
                node.y = offset + index * y_gap

    # -- item operations -------------------------------------------------
    def _create_edge_item(self, edge_id: str) -> None:
        if self.project is None:
            return
        edge = self.project.edge(edge_id)
        if edge is None:
            return
        source = self.node_items.get(edge.source)
        target = self.node_items.get(edge.target)
        if source is None or target is None:
            return
        item = EdgeItem(edge, source, target, self._mono)
        self.scene().addItem(item)
        self.edge_items[edge.id] = item

    def add_node_item(self, node_id: str) -> None:
        if self.project is None or node_id in self.node_items:
            return
        node = self.project.node(node_id)
        if node is None:
            return
        item = NodeItem(node, self._mono)
        item.setPos(node.x, node.y)
        self.scene().addItem(item)
        self.node_items[node.id] = item
        self.scene().clearSelection()
        item.setSelected(True)
        self.update()

    def add_edge_item(self, edge_id: str) -> None:
        self._create_edge_item(edge_id)
        self.update()

    def remove_edge_item(self, edge_id: str) -> None:
        item = self.edge_items.pop(edge_id, None)
        if item is not None:
            self.scene().removeItem(item)

    def remove_node_item(self, node_id: str) -> None:
        for edge_id in [key for key, item in self.edge_items.items()
                        if node_id in (item.edge.source, item.edge.target)]:
            self.remove_edge_item(edge_id)
        item = self.node_items.pop(node_id, None)
        if item is not None:
            self.scene().removeItem(item)
        self.update()

    def refresh_node(self, node_id: str) -> None:
        item = self.node_items.get(node_id)
        if item is None or self.project is None:
            return
        node = self.project.node(node_id)
        if node is None:
            return
        item.node = node
        item.sync_from_node()
        for edge_item in self.edge_items.values():
            if node_id in (edge_item.edge.source, edge_item.edge.target):
                edge_item.update_path()

    def refresh_all_edges(self) -> None:
        for item in self.edge_items.values():
            item.update_path()

    def select_node(self, node_id: str, focus: bool = False) -> None:
        item = self.node_items.get(node_id)
        if item is None:
            return
        self.scene().clearSelection()
        item.setSelected(True)
        if focus:
            self.centerOn(item.center())
            self.update()

    def selected_node_id(self) -> str | None:
        for item in self.scene().selectedItems():
            if isinstance(item, NodeItem):
                return item.node.id
        return None

    def view_center(self) -> tuple[float, float]:
        center = self.mapToScene(self.viewport().rect().center())
        return center.x() - NODE_WIDTH / 2, center.y() - NODE_HEIGHT / 2

    # -- connect mode ----------------------------------------------------
    def set_connect_mode(self, enabled: bool) -> None:
        self.connect_mode = enabled
        if not enabled:
            self._clear_pending()
        self.setCursor(Qt.CrossCursor if enabled else Qt.ArrowCursor)
        self.connect_mode_changed.emit(enabled)
        self.update()

    def _clear_pending(self) -> None:
        if self._pending_source and self._pending_source in self.node_items:
            item = self.node_items[self._pending_source]
            item._pending = False
            item.update()
        self._pending_source = None

    def _handle_connect_click(self, item: NodeItem) -> None:
        node_id = item.node.id
        if self._pending_source is None:
            self._pending_source = node_id
            item._pending = True
            item.update()
            return
        if self._pending_source == node_id:
            self._clear_pending()
            return
        source = self._pending_source
        self._clear_pending()
        self.connection_requested.emit(source, node_id)

    # -- view transform --------------------------------------------------
    def zoom_in(self) -> None:
        self._apply_zoom(1.2)

    def zoom_out(self) -> None:
        self._apply_zoom(1 / 1.2)

    def _apply_zoom(self, factor: float) -> None:
        current = self.transform().m11()
        target = current * factor
        if target < 0.25 or target > 2.6:
            return
        self.scale(factor, factor)
        self.zoom_changed.emit(self.transform().m11())

    def reset_zoom(self) -> None:
        self.resetTransform()
        self.zoom_changed.emit(1.0)

    def fit_to_view(self) -> None:
        if not self.node_items:
            return
        rect = self.scene().itemsBoundingRect().adjusted(-80, -80, 80, 80)
        self.fitInView(rect, Qt.KeepAspectRatio)
        if self.transform().m11() > 1.4:
            self.resetTransform()
            self.centerOn(self.scene().itemsBoundingRect().center())
        self.zoom_changed.emit(self.transform().m11())

    # -- events ----------------------------------------------------------
    def _emit_selection(self) -> None:
        selected = self.scene().selectedItems()
        nodes = [item for item in selected if isinstance(item, NodeItem)]
        if nodes:
            self.selection_changed.emit(nodes[0].node.id)
            return
        edges = [item for item in selected if isinstance(item, EdgeItem)]
        if edges:
            self.selection_changed.emit(("edge", edges[0].edge.id))
            return
        self.selection_changed.emit(None)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MiddleButton:
            self._panning = True
            self._pan_start = event.position().toPoint()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        item = self.itemAt(event.position().toPoint())
        if (
            event.button() == Qt.LeftButton
            and self.connect_mode
            and isinstance(item, NodeItem)
        ):
            self._handle_connect_click(item)
            event.accept()
            return
        if event.button() == Qt.LeftButton and item is None:
            self._panning = True
            self._pan_start = event.position().toPoint()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._panning:
            delta = event.position().toPoint() - self._pan_start
            self._pan_start = event.position().toPoint()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._panning and event.button() in (Qt.MiddleButton, Qt.LeftButton):
            self._panning = False
            self.setCursor(Qt.CrossCursor if self.connect_mode else Qt.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        factor = 1.0015 ** event.angleDelta().y()
        current = self.transform().m11()
        if 0.25 <= current * factor <= 2.6:
            self.scale(factor, factor)
            self.zoom_changed.emit(self.transform().m11())
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Delete:
            node_ids = [item.node.id for item in self.scene().selectedItems() if isinstance(item, NodeItem)]
            edge_ids = [item.edge.id for item in self.scene().selectedItems() if isinstance(item, EdgeItem)]
            if node_ids or edge_ids:
                self.delete_requested.emit(node_ids, edge_ids)
            event.accept()
            return
        if event.key() == Qt.Key_Escape:
            if self._pending_source:
                self._clear_pending()
            elif self.connect_mode:
                self.set_connect_mode(False)
            event.accept()
            return
        super().keyPressEvent(event)

    # -- painting --------------------------------------------------------
    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        painter.fillRect(rect, QColor(COLORS.bg))
        grid = 28
        left = int(rect.left()) - (int(rect.left()) % grid)
        top = int(rect.top()) - (int(rect.top()) % grid)
        painter.setPen(QPen(QColor("#212125"), 1))
        x = left
        while x < rect.right():
            y = top
            while y < rect.bottom():
                painter.drawPoint(int(x), int(y))
                y += grid
            x += grid

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        super().drawForeground(painter, rect)
        if self.node_items:
            return
        center = self.mapToScene(self.viewport().rect().center())
        painter.save()
        painter.setPen(QColor(COLORS.text_muted))
        font = QFont(self.font())
        font.setPointSizeF(12.5)
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.drawText(
            QRectF(center.x() - 260, center.y() - 34, 520, 24),
            Qt.AlignCenter,
            "No stages in this project",
        )
        font.setPointSizeF(9.2)
        font.setWeight(QFont.Normal)
        painter.setFont(font)
        painter.setPen(QColor(COLORS.text_dim))
        painter.drawText(
            QRectF(center.x() - 260, center.y() + 4, 520, 36),
            Qt.AlignHCenter | Qt.AlignTop,
            "Add a stage from the toolbar, then connect stages to describe relationships.",
        )
        painter.restore()


def confirm(parent: QWidget, title: str, text: str) -> bool:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(QMessageBox.Question)
    box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    box.setDefaultButton(QMessageBox.No)
    return box.exec() == QMessageBox.Yes
