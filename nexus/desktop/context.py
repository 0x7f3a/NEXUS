"""Application services shared by the NEXUS desktop screens."""

from __future__ import annotations

import logging

from nexus.catalog.loader import load_catalog
from nexus.catalog.models import ToolCatalog
from nexus.config.settings import Settings, save_settings
from nexus.core.analysis import AnalysisResult, analyze_project
from nexus.core.models import Project
from nexus.mitre.cache import MitreCache
from nexus.mitre.client import MitreClient
from nexus.recommender.ranking import BASELINE_LABEL, resolve_ranker
from nexus.storage.database import Database
from nexus.storage.repositories import ActivityRepository, ProjectRepository

log = logging.getLogger(__name__)


class AppContext:
    """Owns persistence, the catalog, ATT&CK data and projects."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.paths = settings.paths.ensure()
        self.database = Database(self.paths.database_file)
        self.projects = ProjectRepository(self.database)
        self.activity = ActivityRepository(self.database)
        self.catalog: ToolCatalog = load_catalog()
        self.mitre_cache = MitreCache(self.paths.cache_dir, settings.mitre_cache_ttl_days)
        self.mitre = MitreClient(
            cache=self.mitre_cache,
            allow_network=settings.allow_network,
            dataset_url=settings.mitre_dataset_url,
        )
        self.mitre.load()
        self.current_project: Project | None = None
        self.last_analysis: AnalysisResult | None = None
        self._analysis_project_id: str | None = None

    # -- settings --------------------------------------------------------
    def save_settings(self) -> None:
        save_settings(self.settings)
        self.mitre.allow_network = self.settings.allow_network
        self.mitre.dataset_url = self.settings.mitre_dataset_url
        self.mitre_cache.ttl_days = self.settings.mitre_cache_ttl_days

    def analysis_for_current_project(self) -> AnalysisResult | None:
        if self.last_analysis is None:
            return None
        if self.current_project is None or self.last_analysis.project_id != self.current_project.id:
            return None
        if self._analysis_project_id != self.current_project.id:
            return None
        return self.last_analysis

    # -- analysis --------------------------------------------------------
    def run_analysis(self, project: Project) -> AnalysisResult:
        result = analyze_project(
            project,
            self.catalog,
            self.settings,
            mitre=self.mitre.index,
        )
        self.record_analysis(result)
        return result

    def record_analysis(self, result: AnalysisResult) -> None:
        """Store a completed analysis and record it in the local activity log."""
        self.last_analysis = result
        self._analysis_project_id = result.project_id
        self.activity.log(
            "analysis",
            f"Analysed '{result.project_name}': {result.recommendation_count} recommendations "
            f"({result.method})",
            result.project_id,
        )

    # -- projects --------------------------------------------------------
    def save_project(self, project: Project) -> None:
        self.projects.save(project)
        self.activity.log("project.save", f"Saved '{project.name}'", project.id)
        self.current_project = project

    def open_project(self, project: Project) -> None:
        self.current_project = project
        self.activity.log("project.open", f"Opened '{project.name}'", project.id)

    @property
    def settings_method_label(self) -> str:
        return resolve_ranker(self.settings.ranking_model_path).method_label or BASELINE_LABEL

    @property
    def method_label(self) -> str:
        return self.last_analysis.method if self.last_analysis else self.settings_method_label
