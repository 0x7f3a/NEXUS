"""Keyboard shortcuts shown in the help dialog, tooltips and README."""

from __future__ import annotations

# Navigation key -> key sequence. These are registered by MainWindow.
NAV_HINTS: dict[str, str] = {
    "overview": "Ctrl+1",
    "projects": "Ctrl+2",
    "workspace": "Ctrl+3",
    "mitre": "Ctrl+4",
    "catalog": "Ctrl+5",
    "analysis": "Ctrl+6",
    "reports": "Ctrl+7",
    "settings": "Ctrl+8",
    "about": "F1",
}

SHORTCUT_GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Project",
        [
            ("Ctrl+N", "New project"),
            ("Ctrl+O", "Open the project library"),
            ("Ctrl+S", "Save the open project"),
            ("Ctrl+Shift+S", "Export the open project to a file"),
        ],
    ),
    (
        "Analysis and reports",
        [
            ("F5", "Run DONE analysis on the open project"),
            ("Ctrl+E", "Export the latest analysis as JSON"),
            ("Ctrl+Shift+E", "Export the latest analysis as Markdown"),
        ],
    ),
    (
        "Graph editing",
        [
            ("Ctrl+Z", "Undo"),
            ("Ctrl+Shift+Z", "Redo"),
            ("Ctrl+Y", "Redo (alternative)"),
            ("Delete", "Delete the selected stage or connection (canvas focus)"),
            ("Esc", "Cancel connect mode or a pending connection (canvas focus)"),
        ],
    ),
    (
        "Go to screen",
        [
            ("Ctrl+1", "Overview"),
            ("Ctrl+2", "Projects"),
            ("Ctrl+3", "Graph workspace"),
            ("Ctrl+4", "MITRE ATT&CK"),
            ("Ctrl+5", "Tool catalog"),
            ("Ctrl+6", "Analysis results"),
            ("Ctrl+7", "Reports"),
            ("Ctrl+8", "Settings"),
            ("F1", "About NEXUS"),
        ],
    ),
    (
        "Application",
        [
            ("Ctrl+Q", "Quit NEXUS"),
            ("Ctrl+/", "Show this shortcut list"),
        ],
    ),
]
