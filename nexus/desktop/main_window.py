"""NEXUS main window: navigation, screens and project orchestration."""

from __future__ import annotations

import logging
import re
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from nexus import APP_DESCRIPTION, APP_NAME, __version__
from nexus.core.models import Project
from nexus.desktop.branding import app_icon
from nexus.desktop.context import AppContext
from nexus.desktop.shortcuts import NAV_HINTS
from nexus.desktop.theme import COLORS, SIZES, Typography
from nexus.desktop.workers import AnalysisWorker
from nexus.gui.dialogs.project_dialogs import ProjectDialog, ask_text, confirm, error, information
from nexus.gui.dialogs.shortcuts_dialog import ShortcutsDialog
from nexus.gui.navigation import NavigationRail
from nexus.gui.screens.about_screen import AboutScreen
from nexus.gui.screens.analysis_screen import AnalysisScreen
from nexus.gui.screens.catalog_screen import CatalogScreen
from nexus.gui.screens.mitre_screen import MitreScreen
from nexus.gui.screens.overview_screen import OverviewScreen
from nexus.gui.screens.projects_screen import ProjectsScreen
from nexus.gui.screens.reports_screen import ReportsScreen
from nexus.gui.screens.settings_screen import SettingsScreen
from nexus.gui.screens.workspace_screen import WorkspaceScreen
from nexus.reporting.json_export import write_json_report
from nexus.reporting.markdown_export import write_markdown_report
from nexus.storage.project_io import ProjectFormatError, load_project_file, save_project_file

log = logging.getLogger(__name__)

SCREEN_TITLES = {
    "overview": ("Overview", "Workspace summary and recent activity"),
    "projects": ("Projects", "Assessment plans stored locally"),
    "workspace": ("Graph workspace", "Build connected assessment stages"),
    "mitre": ("MITRE ATT&CK", "Technique browser and associations"),
    "catalog": ("Tool catalog", "Documented tools, prerequisites and limits"),
    "analysis": ("Analysis results", "Explainable tool recommendations"),
    "reports": ("Reports", "Structured export and history"),
    "settings": ("Settings", "Local configuration"),
    "about": ("About NEXUS", APP_DESCRIPTION),
}


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext, typography: Typography) -> None:
        super().__init__()
        self.context = context
        self.typography = typography
        self._worker: AnalysisWorker | None = None
        self._autosave_minutes = 0

        self.setWindowTitle(f"{APP_NAME} — {APP_DESCRIPTION}")
        self.setWindowIcon(app_icon())
        self.resize(1420, 900)
        self.setMinimumSize(1120, 720)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.rail = NavigationRail()
        layout.addWidget(self.rail)

        content = QVBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)
        content.addWidget(self._build_topbar())

        self.stack = QStackedWidget()
        content.addWidget(self.stack, 1)
        layout.addLayout(content, 1)
        self.setCentralWidget(central)

        self.overview = OverviewScreen(context)
        self.projects = ProjectsScreen(context)
        self.workspace = WorkspaceScreen(context)
        self.mitre = MitreScreen(context)
        self.catalog = CatalogScreen(context)
        self.analysis = AnalysisScreen(context)
        self.reports = ReportsScreen(context)
        self.settings = SettingsScreen(context)
        self.about = AboutScreen(on_shortcuts=self.show_shortcuts)
        self.screens = {
            "overview": self.overview,
            "projects": self.projects,
            "workspace": self.workspace,
            "mitre": self.mitre,
            "catalog": self.catalog,
            "analysis": self.analysis,
            "reports": self.reports,
            "settings": self.settings,
            "about": self.about,
        }
        for screen in self.screens.values():
            self.stack.addWidget(screen)

        self._connect_signals()
        self._install_shortcuts()
        self._build_statusbar()
        self.workspace.unload()
        self.rail.set_workspace_enabled(False)
        self.navigate("overview")
        self._setup_autosave()
        if context.settings.migration_notice:
            self.status(context.settings.migration_notice, 12000)

    # -- chrome ----------------------------------------------------------
    def _build_topbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(SIZES["topbar"])
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(28, 0, 28, 0)
        layout.setSpacing(12)
        titles = QVBoxLayout()
        titles.setSpacing(1)
        self.screen_title = QLabel("Overview")
        self.screen_title.setStyleSheet(f"color: {COLORS.text}; font-size: 14px; font-weight: 600;")
        self.screen_subtitle = QLabel("")
        self.screen_subtitle.setProperty("role", "caption")
        titles.addWidget(self.screen_title)
        titles.addWidget(self.screen_subtitle)
        layout.addLayout(titles, 1)
        self.project_chip = QLabel("NO PROJECT OPEN")
        self.project_chip.setProperty("role", "chip")
        self.project_chip.setFixedHeight(22)
        self.project_chip.setMaximumWidth(260)
        self.method_chip = QLabel("DETERMINISTIC BASELINE")
        self.method_chip.setProperty("role", "chip")
        self.method_chip.setFixedHeight(22)
        self.method_chip.setMaximumWidth(260)
        self.method_chip.setToolTip("Recommendation method used for the next DONE analysis")
        layout.addWidget(self.project_chip, 0, Qt.AlignVCenter)
        layout.addWidget(self.method_chip, 0, Qt.AlignVCenter)
        return bar

    def _build_statusbar(self) -> None:
        bar = self.statusBar()
        bar.setSizeGripEnabled(False)
        bar.setStyleSheet(
            f"QStatusBar {{ background: {COLORS.bg_secondary}; color: {COLORS.text_dim}; "
            f"border-top: 1px solid {COLORS.border}; font-size: 10.5px; }}"
            f"QStatusBar::item {{ border: none; }}"
        )
        self._status_version = QLabel(f"NEXUS {__version__}   ·   Linux")
        self._status_version.setProperty("role", "dim")
        bar.addPermanentWidget(self._status_version)
        bar.showMessage("Ready. Local analysis only — NEXUS never executes tools.", 8000)

    def _install_shortcuts(self) -> None:
        self._shortcuts: list[QShortcut] = []
        shortcuts = [
            ("Ctrl+N", self.new_project),
            ("Ctrl+O", lambda: self.navigate("projects")),
            ("Ctrl+S", self.save_current),
            ("Ctrl+Shift+S", self.save_as),
            ("Ctrl+E", lambda: self.export_report("json")),
            ("Ctrl+Shift+E", lambda: self.export_report("markdown")),
            ("F5", self.run_analysis),
            ("Ctrl+Z", self.workspace.undo),
            ("Ctrl+Shift+Z", self.workspace.redo),
            ("Ctrl+Y", self.workspace.redo),
            ("Ctrl+Q", self.close),
            ("Ctrl+/", self.show_shortcuts),
        ]
        shortcuts += [
            (keys, lambda key=key: self.navigate(key)) for key, keys in NAV_HINTS.items()
        ]
        for keys, handler in shortcuts:
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.activated.connect(handler)
            self._shortcuts.append(shortcut)

    def show_shortcuts(self) -> None:
        ShortcutsDialog(self).exec()

    # -- signals ---------------------------------------------------------
    def _connect_signals(self) -> None:
        self.rail.navigate.connect(self.navigate)
        self.overview.new_project_requested.connect(self.new_project)
        self.overview.open_projects_requested.connect(lambda: self.navigate("projects"))
        self.overview.open_project_requested.connect(self.open_project)

        self.projects.new_project_requested.connect(self.new_project)
        self.projects.import_project_requested.connect(self.import_project)
        self.projects.open_project_requested.connect(self.open_project)
        self.projects.rename_project_requested.connect(self.rename_project)
        self.projects.delete_project_requested.connect(self.delete_project)

        self.workspace.dirty_changed.connect(lambda _dirty: self._refresh_project_chip())
        self.workspace.done_requested.connect(self.run_analysis)
        self.workspace.save_requested.connect(self.save_current)
        self.workspace.status_message.connect(self.status)
        self.workspace.selection_changed.connect(self._workspace_selection_changed)

        self.analysis.edit_node.connect(self.edit_node)
        self.analysis.back_to_graph.connect(lambda: self.navigate("workspace"))
        self.analysis.rerun_requested.connect(self.run_analysis)
        self.analysis.export_requested.connect(self.export_report)

        self.mitre.associate_requested.connect(self.associate_technique)
        self.reports.export_requested.connect(self.export_report)
        self.reports.back_to_analysis.connect(lambda: self.navigate("analysis"))
        self.settings.settings_saved.connect(self._settings_changed)

    # -- navigation ------------------------------------------------------
    def navigate(self, key: str) -> None:
        if key not in self.screens:
            return
        if key in {"workspace", "mitre"} and self.context.current_project is None:
            self.navigate("projects")
            self.status("Create or open a project first.")
            return
        self.stack.setCurrentWidget(self.screens[key])
        self.rail.set_active(key)
        title, subtitle = SCREEN_TITLES[key]
        self.screen_title.setText(title)
        if key == "workspace" and self.context.current_project is not None:
            subtitle = self.context.current_project.name
        self.screen_subtitle.setText(subtitle)

        if key == "overview":
            self.overview.refresh()
        elif key == "projects":
            self.projects.refresh()
        elif key == "workspace":
            self.rail.set_expanded(False)
            self.workspace.show_inspector()
            self.workspace.canvas.setFocus()
        elif key == "mitre":
            selected = self.workspace.canvas.selected_node_id()
            self.mitre.set_project(self.context.current_project, selected)
        elif key == "analysis":
            self._sync_analysis_screen()
        elif key == "reports":
            self.reports.refresh()
        elif key == "catalog":
            self.catalog.refresh()
        elif key == "settings":
            self.settings._refresh_mitre_status()
        self._refresh_project_chip()

    def _sync_analysis_screen(self) -> None:
        result = self.context.last_analysis
        project = self.context.current_project
        if result is not None and project is not None and result.project_id == project.id:
            self.analysis.set_result(result, project)
        else:
            self.analysis.stack.setCurrentIndex(0)

    def _refresh_project_chip(self) -> None:
        project = self.context.current_project
        if project is None:
            self.project_chip.setText("NO PROJECT OPEN")
        else:
            suffix = " · UNSAVED" if self.workspace.has_unsaved() else ""
            self.project_chip.setText(project.name.upper() + suffix)
        self.rail.set_workspace_enabled(project is not None)
        self.rail.set_active(self._active_key())
        self.method_chip.setText(self.context.settings_method_label.upper())

    def _active_key(self) -> str:
        widget = self.stack.currentWidget()
        for key, screen in self.screens.items():
            if screen is widget:
                return key
        return "overview"

    # -- project flows ---------------------------------------------------
    def _confirm_discard(self) -> bool:
        if not self.workspace.has_unsaved():
            return True
        box = QMessageBox(self)
        box.setWindowTitle("Unsaved changes")
        box.setIcon(QMessageBox.Warning)
        box.setText("The open project has unsaved graph changes.")
        box.setInformativeText("Save before continuing?")
        save = box.addButton("Save", QMessageBox.AcceptRole)
        discard = box.addButton("Discard", QMessageBox.DestructiveRole)
        cancel = box.addButton("Cancel", QMessageBox.RejectRole)
        box.setDefaultButton(save)
        box.exec()
        clicked = box.clickedButton()
        if clicked is save:
            return self.save_current()
        if clicked is discard:
            return True
        if clicked is cancel:
            return False
        return False

    def new_project(self) -> None:
        if not self._confirm_discard():
            return
        dialog = ProjectDialog(
            "New project",
            "Name the assessment plan. You can add stages and connections next.",
            parent=self,
        )
        if dialog.exec() != QDialog.Accepted:
            return
        name, description = dialog.values()
        project = Project(name=name, description=description)
        self.context.projects.save(project)
        self.context.activity.log("project.create", f"Created '{project.name}'", project.id)
        self._activate_project(project)
        self.status(f"Project '{project.name}' created.")
        self.navigate("workspace")

    def _activate_project(self, project: Project) -> None:
        self.context.open_project(project)
        self.workspace.load_project(project)
        self.projects.refresh()
        self.overview.refresh()
        self._refresh_project_chip()

    def open_project(self, project_id: str) -> None:
        if not self._confirm_discard():
            return
        project = self.context.projects.get(project_id)
        if project is None:
            error(self, "Project not found", "This project no longer exists in the local database.")
            self.projects.refresh()
            return
        self._activate_project(project)
        self.navigate("workspace")
        self.status(f"Opened '{project.name}'.")

    def save_current(self, silent: bool = False) -> bool:
        project = self.workspace.project
        if project is None:
            return False
        try:
            self.context.save_project(project)
        except Exception as exc:
            log.exception("project save failed")
            error(self, "Save failed", f"The project could not be saved: {exc}")
            return False
        self.workspace.mark_saved()
        self.overview.refresh()
        self.projects.refresh()
        self._refresh_project_chip()
        if not silent:
            self.status(f"Saved '{project.name}'.")
        return True

    def save_as(self) -> None:
        if self.workspace.project is None:
            self.status("No project open.")
            return
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", self.workspace.project.name).strip("-") or "project"
        suggested = str(Path.home() / f"{safe}.nexus.json")
        path, _ = QFileDialog.getSaveFileName(self, "Export project file", suggested, "NEXUS project (*.nexus.json *.json)")
        if not path:
            return
        try:
            save_project_file(self.workspace.project, Path(path))
        except OSError as exc:
            error(self, "Export failed", f"The project file could not be written: {exc}")
            return
        self.context.activity.log("project.export", f"Exported '{self.workspace.project.name}'", self.workspace.project.id)
        self.status(f"Project exported to {path}.")
        self._refresh_project_chip()

    def import_project(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Import project file", str(Path.home()), "NEXUS project (*.json)")
        if not path:
            return
        try:
            project = load_project_file(Path(path))
        except ProjectFormatError as exc:
            error(self, "Import rejected", str(exc))
            return
        existing = self.context.projects.get(project.id)
        if existing is not None and not confirm(
            self, "Project already exists", f"A project with ID {project.id} exists. Replace it?", "Replace"
        ):
            return
        self.context.projects.save(project)
        self.context.activity.log("project.import", f"Imported '{project.name}' from {Path(path).name}", project.id)
        self._activate_project(project)
        self.navigate("workspace")
        self.status(f"Imported '{project.name}'.")

    def rename_project(self, project_id: str) -> None:
        project = self.context.projects.get(project_id)
        if project is None:
            return
        values = ask_text(self, "Rename project", "Update the project name.", name=project.name)
        if values is None:
            return
        name, _description = values
        self.context.projects.rename(project_id, name)
        self.context.activity.log("project.rename", f"Renamed to '{name}'", project_id)
        if self.context.current_project is not None and self.context.current_project.id == project_id:
            self.context.current_project.name = name
            self.workspace.project.name = name
        self.projects.refresh()
        self.overview.refresh()
        self._refresh_project_chip()
        self.status("Project renamed.")

    def delete_project(self, project_id: str) -> None:
        summary = next((item for item in self.context.projects.list_summaries() if item.id == project_id), None)
        if summary is None:
            return
        if not confirm(self, "Delete project", f"Delete '{summary.name}' and its graph from the local database?"):
            return
        self.context.projects.delete(project_id)
        self.context.activity.log("project.delete", f"Deleted '{summary.name}'")
        if self.context.current_project is not None and self.context.current_project.id == project_id:
            self.context.current_project = None
            self.workspace.unload()
            self.workspace.mark_saved()
        self.projects.refresh()
        self.overview.refresh()
        self._refresh_project_chip()
        self.status("Project deleted.")

    # -- workspace -------------------------------------------------------
    def _workspace_selection_changed(self, selection: object) -> None:
        node_id = selection if isinstance(selection, str) else None
        self.mitre.set_project(self.context.current_project, node_id)

    def edit_node(self, node_id: str) -> None:
        self.navigate("workspace")
        self.workspace.select_node(node_id)

    def associate_technique(self, technique_id: str) -> None:
        node_id = self.workspace.canvas.selected_node_id()
        if node_id is None or self.context.current_project is None:
            self.status("Select a stage in the graph workspace first.")
            return
        self.workspace.associate_technique(node_id, technique_id)
        self.mitre.set_project(self.context.current_project, node_id)
        node = self.context.current_project.node(node_id)
        self.status(f"{technique_id} associated with '{node.display_name if node else 'stage'}'.")

    # -- analysis --------------------------------------------------------
    def run_analysis(self) -> None:
        project = self.workspace.project
        if project is None:
            self.status("No project open.")
            return
        if not project.nodes:
            error(self, "Nothing to analyse", "Add at least one stage before running DONE.")
            return
        if self._worker is not None and self._worker.isRunning():
            self.status("Analysis already running.")
            return
        self.workspace.set_busy(True, "Running local validation and recommendations…")
        self.status("Analysing graph locally…")
        self._worker = AnalysisWorker(
            project,
            self.context.catalog,
            self.context.settings,
            self.context.mitre.index,
            self,
        )
        self._worker.finished_ok.connect(self._analysis_finished)
        self._worker.failed.connect(self._analysis_failed)
        self._worker.start()

    def _analysis_finished(self, result: object) -> None:
        self.workspace.set_busy(False)
        if self.workspace.project is None:
            return
        self.context.record_analysis(result)  # type: ignore[arg-type]
        self.workspace._update_counts()
        self.analysis.set_result(result, self.workspace.project)  # type: ignore[arg-type]
        self.navigate("analysis")
        self.status(
            f"Analysis complete: {result.recommendation_count} recommendations ({result.method})."  # type: ignore[attr-defined]
        )
        self.reports.refresh()
        if result.validation.get("errors"):  # type: ignore[attr-defined]
            self.status("Analysis complete with validation errors. Review the results banner.")

    def _analysis_failed(self, message: str) -> None:
        self.workspace.set_busy(False)
        error(self, "Analysis failed", message)
        self.status("Analysis failed.")

    # -- exports ---------------------------------------------------------
    def export_report(self, fmt: str) -> None:
        analysis = self.context.last_analysis
        project = self.context.current_project
        if analysis is None or project is None or analysis.project_id != project.id:
            information(self, "No analysis", "Run DONE in a project before exporting a report.")
            return
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", project.name).strip("-") or "project"
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        reports_dir = self.context.paths.data_dir / "reports"
        extension = "json" if fmt == "json" else "md"
        suggested = reports_dir / f"{safe}-{stamp}.{extension}"
        path_text, _ = QFileDialog.getSaveFileName(
            self,
            "Export report",
            str(suggested),
            "JSON report (*.json)" if fmt == "json" else "Markdown report (*.md)",
        )
        if not path_text:
            return
        path = Path(path_text)
        try:
            if fmt == "json":
                write_json_report(project, analysis, path)
            else:
                write_markdown_report(project, analysis, path)
        except OSError as exc:
            error(self, "Export failed", f"The report could not be written: {exc}")
            return
        self.context.activity.record_report(project.id, fmt, str(path))
        self.context.activity.log("report.export", f"Exported {fmt.upper()} report to {path}", project.id)
        self.reports.refresh()
        self.status(f"Report written to {path}.")

    # -- settings and autosave -------------------------------------------
    def _settings_changed(self) -> None:
        self.method_chip.setText(self.context.settings_method_label.upper())
        interval = self.context.settings.autosave_interval_minutes
        self._autosave_minutes = 0
        self.status(f"Settings saved. Autosave every {interval} minute(s)." if interval else "Settings saved. Autosave is off.")

    def _setup_autosave(self) -> None:
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(30_000)
        self._autosave_timer.timeout.connect(self._autosave_tick)
        self._autosave_timer.start()

    def _autosave_tick(self) -> None:
        interval = self.context.settings.autosave_interval_minutes
        if interval <= 0 or not self.workspace.has_unsaved() or self.workspace.project is None:
            return
        self._autosave_minutes += 0.5
        if self._autosave_minutes >= interval:
            self._autosave_minutes = 0
            if self.save_current(silent=True):
                self.status("Autosaved project.")

    # -- misc ------------------------------------------------------------
    def status(self, message: str, timeout: int = 6000) -> None:
        self.statusBar().showMessage(message, timeout)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if not self._confirm_discard():
            event.ignore()
            return
        if self._worker is not None and self._worker.isRunning():
            # Destroying a running QThread aborts the process, so wait for the
            # local analysis and keep the window open if it takes too long.
            if not self._worker.wait(15000):
                self.status("Analysis is still running. Close again when it finishes.")
                event.ignore()
                return
        event.accept()
