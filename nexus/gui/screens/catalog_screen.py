"""Searchable security-tool catalog."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS, SPACE
from nexus.gui.widgets import Card, muted, primary_button
from nexus.catalog.models import Tool


class CatalogScreen(QWidget):
    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 24, 36, 24)
        root.setSpacing(SPACE["md"])

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        eyebrow = QLabel("CURATED REFERENCE")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("Tool catalog")
        title.setProperty("role", "title")
        self.subtitle = muted(
            f"{len(context.catalog.tools)} documented tools. Metadata only — NEXUS never installs or runs them.",
            wrap=True,
        )
        titles.addWidget(eyebrow)
        titles.addWidget(title)
        titles.addWidget(self.subtitle)
        header.addLayout(titles, 1)
        root.addLayout(header)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search tools, capabilities, ATT&CK techniques…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._render_list)
        self.category = QComboBox()
        self.category.addItem("All categories", "")
        for category in context.catalog.categories():
            self.category.addItem(category, category)
        self.category.currentIndexChanged.connect(self._render_list)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.category, 0)
        root.addLayout(filters)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(1)
        self.list = QListWidget()
        self.list.setMinimumWidth(260)
        self.list.currentRowChanged.connect(self._show_selected)
        splitter.addWidget(self.list)

        detail_host = QWidget()
        detail_layout = QVBoxLayout(detail_host)
        detail_layout.setContentsMargins(16, 0, 0, 0)
        detail_layout.setSpacing(0)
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
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

        self._tools: list[Tool] = []
        self._render_list()

    def _render_list(self) -> None:
        tools = self.context.catalog.search(self.search.text(), self.category.currentData() or "")
        self._tools = tools
        self.list.blockSignals(True)
        self.list.clear()
        for tool in tools:
            item = QListWidgetItem(tool.name)
            item.setToolTip(tool.description)
            item.setData(Qt.UserRole, tool.id)
            self.list.addItem(item)
        self.list.blockSignals(False)
        if tools:
            self.list.setCurrentRow(0)
        else:
            self._clear_detail()
            self.detail_layout.addWidget(
                muted("No tool matches this search. Clear the text or choose another category.", wrap=True)
            )

    def _clear_detail(self) -> None:
        while self.detail_layout.count():
            item = self.detail_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def _section(self, title: str, text: str) -> QWidget:
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        label = QLabel(title.upper())
        label.setProperty("role", "caption")
        body = QLabel(text)
        body.setProperty("role", "muted")
        body.setWordWrap(True)
        layout.addWidget(label)
        layout.addWidget(body)
        return wrapper

    def _bullets(self, title: str, items: list[str]) -> QWidget:
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        label = QLabel(title.upper())
        label.setProperty("role", "caption")
        layout.addWidget(label)
        for entry in items:
            row = QLabel(f"·  {entry}")
            row.setProperty("role", "muted")
            row.setWordWrap(True)
            layout.addWidget(row)
        return wrapper

    def _show_selected(self, row: int) -> None:
        if row < 0 or row >= len(self._tools):
            return
        tool = self._tools[row]
        self._clear_detail()
        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        name = QLabel(tool.name)
        name.setStyleSheet(f"font-size: 19px; font-weight: 600; color: {COLORS.text};")
        category = QLabel(tool.category)
        category.setProperty("role", "caption")
        titles.addWidget(name)
        titles.addWidget(category)
        doc = primary_button("Documentation", "external")
        doc.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(tool.documentation_url)))
        header.addLayout(titles, 1)
        header.addWidget(doc, 0, Qt.AlignTop)
        holder = QWidget()
        holder.setLayout(header)
        self.detail_layout.addWidget(holder)

        platforms = QHBoxLayout()
        platforms.setSpacing(6)
        for platform in tool.platforms:
            chip = QLabel(platform)
            chip.setProperty("role", "chip")
            platforms.addWidget(chip)
        platforms.addStretch(1)
        platform_holder = QWidget()
        platform_holder.setLayout(platforms)
        self.detail_layout.addWidget(platform_holder)

        description = Card(padding=16)
        desc = QLabel(tool.description)
        desc.setProperty("role", "muted")
        desc.setWordWrap(True)
        description.body().addWidget(desc)
        self.detail_layout.addWidget(description)

        self.detail_layout.addWidget(self._bullets("Capabilities", tool.capabilities))
        self.detail_layout.addWidget(self._bullets("Prerequisites and dependencies", [*tool.input_requirements, *tool.dependencies]))
        self.detail_layout.addWidget(self._bullets("Limitations", tool.limitations))
        self.detail_layout.addWidget(
            self._section("Relevant stage categories", ", ".join(category.label for category in tool.node_categories))
        )
        self.detail_layout.addWidget(
            self._section("ATT&CK mapping", ", ".join(tool.mitre_techniques) or "No direct mapping recorded.")
        )
        self.detail_layout.addWidget(
            self._section("Documented environments", ", ".join(tool.environments) or "Not specified.")
        )
        note = QLabel(
            "Catalog metadata describes documented functionality only. Confirm scope, licensing and "
            "authorisation before any assessment activity."
        )
        note.setProperty("role", "dim")
        note.setWordWrap(True)
        self.detail_layout.addWidget(note)
        self.detail_layout.addStretch(1)
