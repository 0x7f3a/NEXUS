"""Project dialogs styled with the NEXUS design system."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from nexus.desktop.theme import SPACE
from nexus.gui.widgets import ghost_button, muted, primary_button


class ProjectDialog(QDialog):
    def __init__(
        self,
        title: str,
        subtitle: str,
        name: str = "",
        description: str = "",
        parent: QWidget | None = None,
        ask_description: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(460)
        self.ask_description = ask_description
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 22)
        layout.setSpacing(SPACE["md"])

        eyebrow = QLabel("NEXUS · PROJECT")
        eyebrow.setProperty("role", "eyebrow")
        heading = QLabel(title)
        heading.setProperty("role", "heading")
        layout.addWidget(eyebrow)
        layout.addWidget(heading)
        layout.addWidget(muted(subtitle, wrap=True))

        name_label = QLabel("PROJECT NAME")
        name_label.setProperty("role", "caption")
        self.name_edit = QLineEdit(name)
        self.name_edit.setPlaceholderText("e.g. Internal web estate assessment")
        self.name_edit.setMaxLength(120)
        layout.addWidget(name_label)
        layout.addWidget(self.name_edit)

        self.description_edit = QTextEdit()
        if ask_description:
            description_label = QLabel("DESCRIPTION")
            description_label.setProperty("role", "caption")
            self.description_edit.setPlaceholderText(
                "Scope, authorisation context and objectives of this assessment plan."
            )
            self.description_edit.setFixedHeight(94)
            self.description_edit.setPlainText(description)
            layout.addWidget(description_label)
            layout.addWidget(self.description_edit)

        self.error = QLabel("")
        self.error.setStyleSheet("color: #C7736A; font-size: 11px;")
        layout.addWidget(self.error)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = ghost_button("Cancel")
        cancel.clicked.connect(self.reject)
        self.confirm = primary_button("Create project" if not name else "Save")
        self.confirm.clicked.connect(self._accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.confirm)
        layout.addLayout(buttons)

        self.name_edit.textChanged.connect(self._validate)
        self.name_edit.returnPressed.connect(self._accept)
        self._validate()
        self.name_edit.setFocus()

    def _validate(self) -> None:
        valid = bool(self.name_edit.text().strip())
        self.confirm.setEnabled(valid)
        if not valid:
            self.error.setText("A project name is required.")
        else:
            self.error.setText("")

    def _accept(self) -> None:
        if not self.name_edit.text().strip():
            self._validate()
            return
        self.accept()

    def values(self) -> tuple[str, str]:
        description = self.description_edit.toPlainText().strip() if self.ask_description else ""
        return self.name_edit.text().strip(), description


def ask_text(parent: QWidget | None, title: str, subtitle: str, name: str = "") -> tuple[str, str] | None:
    dialog = ProjectDialog(title, subtitle, name=name, parent=parent, ask_description=False)
    if dialog.exec() == QDialog.Accepted:
        return dialog.values()
    return None


def confirm(parent: QWidget | None, title: str, text: str, confirm_text: str = "Delete") -> bool:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Warning)
    box.setText(text)
    box.setInformativeText("This action cannot be undone.")
    yes = box.addButton(confirm_text, QMessageBox.DestructiveRole)
    box.addButton("Cancel", QMessageBox.RejectRole)
    box.setDefaultButton(box.buttons()[-1])
    box.exec()
    return box.clickedButton() is yes


def information(parent: QWidget | None, title: str, text: str) -> None:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Information)
    box.setText(text)
    box.addButton("Close", QMessageBox.AcceptRole)
    box.exec()


def error(parent: QWidget | None, title: str, text: str) -> None:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Critical)
    box.setText(text)
    box.addButton("Close", QMessageBox.AcceptRole)
    box.setTextInteractionFlags(Qt.TextSelectableByMouse)
    box.exec()
