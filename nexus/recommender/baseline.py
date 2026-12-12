"""Deterministic, explainable baseline scoring."""

from __future__ import annotations

from nexus.recommender.features import DEFAULT_WEIGHTS, FeatureVector


def score_features(features: FeatureVector, weights: dict[str, float] | None = None) -> float:
    """Weighted sum of features, normalised to 0..1."""
    active = weights or DEFAULT_WEIGHTS
    total_weight = sum(max(0.0, active.get(name, 0.0)) for name in features.names)
    if total_weight <= 0:
        return 0.0
    raw = sum(max(0.0, active.get(name, 0.0)) * getattr(features, name) for name in features.names)
    return max(0.0, min(1.0, raw / total_weight))


def feature_contributions(
    features: FeatureVector, weights: dict[str, float] | None = None
) -> dict[str, float]:
    """Absolute contribution of each feature to the final score."""
    active = weights or DEFAULT_WEIGHTS
    total_weight = sum(max(0.0, active.get(name, 0.0)) for name in features.names) or 1.0
    return {
        name: round(max(0.0, active.get(name, 0.0)) * getattr(features, name) / total_weight, 4)
        for name in features.names
    }
