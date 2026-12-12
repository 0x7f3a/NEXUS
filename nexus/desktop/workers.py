"""Qt worker threads so long work never blocks the interface."""

from __future__ import annotations

import copy
import logging
import traceback
from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Signal

from nexus.config.settings import Settings
from nexus.core.analysis import AnalysisResult, analyze_project
from nexus.core.models import Project
from nexus.mitre.models import MitreIndex

log = logging.getLogger(__name__)


class AnalysisWorker(QThread):
    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        project: Project,
        catalog,
        settings: Settings,
        mitre: MitreIndex,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.project = copy.deepcopy(project)
        self.catalog = catalog
        self.settings = settings
        self.mitre = mitre

    def run(self) -> None:  # noqa: D401 - Qt entry point
        try:
            result: AnalysisResult = analyze_project(
                self.project, self.catalog, self.settings, mitre=self.mitre
            )
            self.finished_ok.emit(result)
        except Exception as exc:  # user-visible failure, never a silent crash
            log.error("analysis failed: %s\n%s", exc, traceback.format_exc())
            self.failed.emit(f"Analysis failed: {exc}")


class FunctionWorker(QThread):
    """Run one callable off the GUI thread and report its result."""

    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(self, function: Callable[[], object], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.function = function

    def run(self) -> None:
        try:
            self.finished_ok.emit(self.function())
        except Exception as exc:
            log.error("background task failed: %s", exc)
            self.failed.emit(str(exc))
