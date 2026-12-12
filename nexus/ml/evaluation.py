"""Ranking evaluation on the labelled seed set (no train/test leakage claims)."""

from __future__ import annotations

from dataclasses import dataclass

from nexus.catalog.models import ToolCatalog
from nexus.ml.dataset import TrainingExample
from nexus.recommender.features import FeatureExtractor


@dataclass
class RankingMetrics:
    precision_at_3: float
    mean_reciprocal_rank: float
    coverage: float
    examples: int

    def as_dict(self) -> dict[str, float | int]:
        return {
            "precision_at_3": round(self.precision_at_3, 4),
            "mean_reciprocal_rank": round(self.mean_reciprocal_rank, 4),
            "coverage": round(self.coverage, 4),
            "examples": self.examples,
        }


def evaluate_weights(
    catalog: ToolCatalog,
    examples: list[TrainingExample],
    weights: dict[str, float],
) -> RankingMetrics:
    """Score rankings per example using only weights supplied by the caller."""
    names = list(weights)
    precision_hits = 0
    reciprocal_total = 0.0
    covered = 0
    total = len(examples)
    extractor = FeatureExtractor(catalog.tools)
    for example in examples:
        scored: list[tuple[float, str]] = []
        for tool in catalog.tools:
            features = extractor.extract(example.node, tool)
            score = sum(weights.get(name, 0.0) * getattr(features, name) for name in names)
            scored.append((score, tool.id))
        scored.sort(reverse=True)
        ranked_ids = [tool_id for _score, tool_id in scored]
        top3 = ranked_ids[:3]
        hits = len(set(top3) & set(example.preferred_tools))
        if hits:
            precision_hits += hits / 3
            covered += 1
        for rank, tool_id in enumerate(ranked_ids, start=1):
            if tool_id in example.preferred_tools:
                reciprocal_total += 1.0 / rank
                break
    return RankingMetrics(
        precision_at_3=precision_hits / max(1, total),
        mean_reciprocal_rank=reciprocal_total / max(1, total),
        coverage=covered / max(1, total),
        examples=total,
    )
