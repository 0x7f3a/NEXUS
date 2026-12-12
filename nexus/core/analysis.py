"""The DONE workflow: validate, analyse the graph, recommend tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from nexus.catalog.models import ToolCatalog
from nexus.config.settings import Settings
from nexus.core.graph_engine import GraphEngine
from nexus.core.models import Project
from nexus.core.validation import validate_project
from nexus.mitre.models import MitreIndex
from nexus.recommender.engine import NodeRecommendation, RecommendationEngine
from nexus.recommender.ranking import Ranker


@dataclass
class AnalysisResult:
    project_id: str
    project_name: str
    generated_at: str
    method: str
    semantic_method: str
    validation: dict[str, object]
    statistics: dict[str, object]
    nodes: list[NodeRecommendation] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def recommendation_count(self) -> int:
        return sum(len(node.recommendations) for node in self.nodes)

    def to_dict(self) -> dict[str, object]:
        return {
            "application": "NEXUS",
            "document": "analysis",
            "project": {"id": self.project_id, "name": self.project_name},
            "generated_at": self.generated_at,
            "method": self.method,
            "semantic_method": self.semantic_method,
            "advisory_only": True,
            "validation": self.validation,
            "statistics": self.statistics,
            "notes": self.notes,
            "nodes": [node.to_dict() for node in self.nodes],
        }


def graph_statistics(project: Project, engine: GraphEngine) -> dict[str, object]:
    depths = engine.depth_by_node()
    categories: dict[str, int] = {}
    for node in project.nodes:
        categories[node.category.label] = categories.get(node.category.label, 0) + 1
    techniques = sorted({technique for node in project.nodes for technique in node.techniques})
    return {
        "nodes": len(project.nodes),
        "edges": len(project.edges),
        "roots": len(engine.roots()),
        "leaves": len(engine.leaves()),
        "isolated": len(engine.isolated()),
        "max_depth": max(depths.values(), default=0),
        "categories": categories,
        "techniques": techniques,
        "has_cycle": engine.has_cycle(),
    }


def analyze_project(
    project: Project,
    catalog: ToolCatalog,
    settings: Settings | None = None,
    mitre: MitreIndex | None = None,
    ranker: Ranker | None = None,
) -> AnalysisResult:
    """Run the complete local DONE workflow. No external action is performed."""
    settings = settings or Settings()
    engine = GraphEngine(project)
    validation = validate_project(project, mitre.ids() if mitre else None)
    recommender = RecommendationEngine(catalog, settings, ranker=ranker, mitre=mitre)

    result = AnalysisResult(
        project_id=project.id,
        project_name=project.name,
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        method=recommender.method_label,
        semantic_method=recommender.semantic_label,
        validation=validation.to_dict(),
        statistics=graph_statistics(project, engine),
        notes=[
            "Recommendations are advisory. NEXUS never installs, starts or executes a tool.",
            "Scores are relative to the curated NEXUS catalog, not real-world effectiveness.",
        ],
    )

    for node in project.nodes:
        neighbourhood = engine.neighbours(node.id)
        categories = {
            neighbour.category
            for neighbour in (project.node(neighbour_id) for neighbour_id in neighbourhood)
            if neighbour is not None
        }
        result.nodes.append(recommender.recommend_for_node(node, categories))
    return result
