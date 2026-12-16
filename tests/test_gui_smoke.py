"""GUI smoke test: runs only when Qt and a display backend are usable."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
except ImportError as exc:  # missing Qt runtime libraries on a headless host
    pytest.skip(f"Qt is not usable here: {exc}", allow_module_level=True)


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance() or QApplication([])
    yield application


def test_main_window_construction(app, settings):
    from nexus.desktop.context import AppContext
    from nexus.desktop.main_window import MainWindow
    from nexus.desktop.theme import apply_theme

    typography = apply_theme(app)
    context = AppContext(settings)
    window = MainWindow(context, typography)
    window.show()
    app.processEvents()
    assert window.stack.count() == 9
    assert window.windowTitle().startswith("NEXUS")
    # Project, export, analysis, undo/redo, navigation and help shortcuts.
    assert len(window._shortcuts) >= 20
    window.navigate("workspace")  # no project: redirects to the project library
    assert window.stack.currentWidget() is window.projects
    window.navigate("catalog")
    assert window.stack.currentWidget() is window.catalog
    assert set(window.catalog._install) == {tool.id for tool in context.catalog.tools}
    window.close()
    app.processEvents()


def test_shortcuts_dialog_construction(app):
    from nexus.gui.dialogs.shortcuts_dialog import ShortcutsDialog

    dialog = ShortcutsDialog()
    assert dialog.windowTitle() == "Keyboard shortcuts"
    dialog.close()
