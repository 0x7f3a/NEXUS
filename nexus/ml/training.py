"""Train the optional linear ranking model from labelled seed examples."""

from __future__ import annotations

from dataclasses import dataclass, field

from nexus.catalog.models import ToolCatalog
from nexus.ml.dataset import TrainingExample, build_training_rows


class TrainingUnavailable(RuntimeError):
    """Raised when optional ML dependencies are absent."""


@dataclass
class TrainingResult:
    weights: dict[str, float]
    feature_names: list[str]
    training_auc: float
    examples: int
    rows: int
    metrics: dict[str, float] = field(default_factory=dict)


def _normalise_weights(coefficients: list[float], names: list[str]) -> dict[str, float]:
    clipped = [max(0.0, value) for value in coefficients]
    total = sum(clipped)
    if total <= 0:
        return {name: 1.0 / len(names) for name in names}
    return {name: round(value / total, 6) for name, value in zip(names, clipped)}


def train_linear_ranker(catalog: ToolCatalog, examples: list[TrainingExample]) -> TrainingResult:
    try:
        import numpy as np
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import roc_auc_score
    except ImportError as exc:
        raise TrainingUnavailable(
            "scikit-learn is required for training. Install with: pip install -e '.[ml]'"
        ) from exc

    rows, labels, _groups, names, _baselines = build_training_rows(catalog, examples)
    X = np.asarray(rows, dtype=float)
    y = np.asarray(labels, dtype=int)
    if y.sum() == 0 or y.sum() == len(y):
        raise ValueError("training labels must contain both classes")

    model = LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0)
    model.fit(X, y)
    scores = model.predict_proba(X)[:, 1]
    auc = float(roc_auc_score(y, scores))
    weights = _normalise_weights([float(value) for value in model.coef_[0]], names)
    return TrainingResult(
        weights=weights,
        feature_names=names,
        training_auc=round(auc, 4),
        examples=len(examples),
        rows=len(rows),
        metrics={"training_auc": round(auc, 4), "positive_rows": int(y.sum())},
    )
