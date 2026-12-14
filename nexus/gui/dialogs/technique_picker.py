"""Searchable ATT&CK technique picker."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from nexus.desktop.theme import SPACE
from nexus.mitre.models import MitreIndex
from nexus.gui.widgets import ghost_button, muted, primary_button


class TechniquePickerDialog(QDialog):
    def __init__(
        self,
        index: MitreIndex,
        already: list[str],
        parent: QWidget | None = None,
        limit: int = 250,
    ) -> None:
        super().__init__(parent)
        self.index = index
        self.already = set(already)
        self.limit = limit
        self.setWindowTitle("Add ATT&CK techniques")
        self.setModal(True)
        self.resize(640, 540)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(SPACE["md"])
        eyebrow = QLabel("MITRE ATT&CK · ENTERPRISE")
        eyebrow.setProperty("role", "eyebrow")
        heading = QLabel("Add techniques")
        heading.setProperty("role", "heading")
        layout.addWidget(eyebrow)
        layout.addWidget(heading)
        layout.addWidget(
            muted("Only techniques from the local ATT&CK snapshot are listed. Associations are your selection.", wrap=True)
        )

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by identifier, name or description")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._populate)
        layout.addWidget(self.search)

        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.ExtendedSelection)
        self.list.setAlternatingRowColors(True)
        self.list.itemDoubleClicked.connect(lambda _item: self._accept())
        layout.addWidget(self.list, 1)

        self.status = QLabel("")
        self.status.setProperty("role", "caption")
        layout.addWidget(self.status)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = ghost_button("Cancel")
        cancel.clicked.connect(self.reject)
        add = primary_button("Add selected")
        add.clicked.connect(self._accept)
        buttons.addWidget(cancel)
        buttons.addWidget(add)
        layout.addLayout(buttons)

        self._populate()
        self.search.setFocus()

    def _populate(self) -> None:
        results = self.index.search(self.search.text())
        available = [technique for technique in results if technique.id not in self.already]
        self.list.clear()
        shown = 0
        for technique in results:
            if shown >= self.limit:
                break
            if technique.id in self.already:
                continue
            label = f"{technique.id}   {technique.name}"
            if technique.tactics:
                label += f"    · {', '.join(technique.tactic_labels)}"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, technique.id)
            item.setToolTip(technique.description)
            self.list.addItem(item)
            shown += 1
        remaining = max(0, len(available) - shown)
        if remaining:
            self.status.setText(
                f"{shown} of {len(available)} techniques shown. Refine the search to narrow the list."
            )
        elif not results:
            self.status.setText("No matching techniques.")
        else:
            self.status.setText(f"{shown} technique{'s' if shown != 1 else ''} available.")

    def selected_ids(self) -> list[str]:
        return [item.data(Qt.UserRole) for item in self.list.selectedItems()]

    def _accept(self) -> None:
        if self.selected_ids():
            self.accept()

    def chosen(self) -> list[str]:
        return self.selected_ids()
