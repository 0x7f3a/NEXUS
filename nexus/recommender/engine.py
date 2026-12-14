"""Recommendation fusion for NEXUS.

Combines category scope, platform compatibility, ATT&CK overlap, objective and
capability text similarity, environment fit and graph context. Everything runs
locally and deterministically unless a trained model is configured.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace

from nexus.catalog.models import Tool, ToolCatalog
from nexus.config.settings import Settings
from nexus.core.models import GraphNode, NodeCategory
from nexus.mitre.models import MitreIndex
from nexus.recommender.baseline import feature_contributions, score_features
from nexus.recommender.explanations import build_alternatives, build_reasons
from nexus.recommender.features import FeatureExtractor, FeatureVector
from nexus.recommender.ranking import Ranker, resolve_ranker
from nexus.recommender.semantic import SemanticModel

log = logging.getLogger(__name__)


@dataclass
class Recommendation:
    tool_id: str
    name: str
    category: str
    description: str
    score: float
    rank: int
    reasons: list[str]
    matched_capabilities: list[str]
    matched_techniques: list[dict[str, str]]
    score_breakdown: dict[str, float]
    platform_compatible: bool
    prerequisites: list[str]
    limitations: list[str]
    alternatives: list[dict[str, object]]
    documentation_url: str

    def to_dict(self) -> dict[str, object]:
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "score": round(self.score, 3),
            "rank": self.rank,
            "reasons": self.reasons,
            "matched_capabilities": self.matched_capabilities,
            "matched_techniques": self.matched_techniques,
            "score_breakdown": self.score_breakdown,
            "platform_compatible": self.platform_compatible,
            "prerequisites": self.prerequisites,
            "limitations": self.limitations,
            "alternatives": self.alternatives,
            "documentation_url": self.documentation_url,
        }


@dataclass
class NodeRecommendation:
    node_id: str
    node_name: str
    category: str
    recommendations: list[Recommendation] = field(default_factory=list)
    signals: dict[str, object] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "category": self.category,
            "signals": self.signals,
            "notes": self.notes,
            "recommendations": [item.to_dict() for item in self.recommendations],
        }


class RecommendationEngine:
    """Ranks curated tools for individual assessment stages."""

    def __init__(
        self,
        catalog: ToolCatalog,
        settings: Settings | None = None,
        ranker: Ranker | None = None,
        mitre: MitreIndex | None = None,
        host_platform: str | None = None,
    ) -> None:
        self.catalog = catalog
        self.settings = settings or Settings()
        self.ranker = ranker or resolve_ranker(self.settings.ranking_model_path)
        self.extractor = FeatureExtractor(catalog.tools, host_platform=host_platform)
        self.host_platform = self.extractor.host_platform
        self.mitre = mitre
        self.semantic = SemanticModel(self.settings.semantic_backend)

    @property
    def method_label(self) -> str:
        return self.ranker.method_label

    @property
    def semantic_label(self) -> str:
        return self.semantic.note

    def _adjust_semantics(self, node: GraphNode, tool: Tool, features: FeatureVector) -> FeatureVector:
        if not self.semantic.active:
            return features
        objective = self.semantic.similarity(
            f"{node.name}. {node.objectives} {node.description}".strip(),
            " ".join(tool.capabilities),
            cache_key=f"{node.id}:{tool.id}",
        )
        if objective is None:
            return features
        return replace(features, objective_similarity=round(objective, 4))

    def _technique_names(self, technique_ids: list[str]) -> list[dict[str, str]]:
        if self.mitre is None:
            return [{"id": technique, "name": ""} for technique in technique_ids]
        return [
            {"id": technique, "name": self.mitre.get(technique).name if self.mitre.get(technique) else ""}
            for technique in technique_ids
        ]

    def recommend_for_node(
        self,
        node: GraphNode,
        neighbour_categories: set[NodeCategory] | None = None,
    ) -> NodeRecommendation:
        neighbours = neighbour_categories or set()
        scored: list[tuple[Tool, FeatureVector, float]] = []
        for tool in self.catalog.tools:
            features = self.extractor.extract(node, tool, neighbours)
            features = self._adjust_semantics(node, tool, features)
            scored.append((tool, features, score_features(features, self.ranker.weights)))
        scored.sort(key=lambda item: (-item[2], item[0].name.lower()))

        result = NodeRecommendation(
            node_id=node.id,
            node_name=node.display_name,
            category=node.category.label,
            signals={
                "operating_system": node.operating_system,
                "host_platform": self.host_platform,
                "environment": node.environment,
                "techniques": list(node.techniques),
                "objectives_present": bool(node.objectives.strip()),
                "neighbours": len(neighbours),
            },
            notes=list(self.ranker.notes) + [self.semantic.note],
        )

        eligible = [
            (tool, features, score)
            for tool, features, score in scored
            if score >= self.settings.min_recommendation_score
        ][: self.settings.max_recommendations_per_node]

        candidates: list[tuple[Tool, float]] = [
            (tool, score)
            for tool, _f, score in scored
            if score >= self.settings.min_recommendation_score
        ]
        for rank, (tool, features, score) in enumerate(eligible, start=1):
            matched_ids = [technique for technique in node.techniques if technique in tool.mitre_techniques]
            from nexus.recommender.features import matched_capabilities

            result.recommendations.append(
                Recommendation(
                    tool_id=tool.id,
                    name=tool.name,
                    category=tool.category,
                    description=tool.description,
                    score=round(score, 4),
                    rank=rank,
                    reasons=build_reasons(
                        node, tool, features, matched_ids, neighbours, self.host_platform
                    ),
                    matched_capabilities=matched_capabilities(node, tool),
                    matched_techniques=self._technique_names(matched_ids),
                    score_breakdown=feature_contributions(features, self.ranker.weights),
                    platform_compatible=tool.supports(self.host_platform),
                    prerequisites=[*tool.input_requirements, *tool.dependencies],
                    limitations=list(tool.limitations),
                    alternatives=build_alternatives(tool, candidates),
                    documentation_url=tool.documentation_url,
                )
            )
        return result
