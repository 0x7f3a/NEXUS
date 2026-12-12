"""Ranking model loading with an honest deterministic fallback."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

from nexus.recommender.features import DEFAULT_WEIGHTS

log = logging.getLogger(__name__)

BASELINE_LABEL = "Deterministic baseline"
SUPPORTED_MODEL_TYPES = {"linear-weights"}


@dataclass(frozen=True)
class Ranker:
    """A weighted feature ranker plus the label shown in the UI and reports."""

    weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    method_label: str = BASELINE_LABEL
    model_version: str = ""
    notes: list[str] = field(default_factory=list)
    trained: bool = False


def _read_weights(payload: object) -> tuple[dict[str, float], str]:
    if not isinstance(payload, dict):
        raise ValueError("model file must contain an object")
    model_type = payload.get("model_type")
    if model_type not in SUPPORTED_MODEL_TYPES:
        raise ValueError(f"unsupported model_type {model_type!r}")
    raw_weights = payload.get("weights")
    if not isinstance(raw_weights, dict):
        raise ValueError("model file has no weights object")
    weights: dict[str, float] = {}
    for name in DEFAULT_WEIGHTS:
        value = raw_weights.get(name, DEFAULT_WEIGHTS[name])
        if not isinstance(value, (int, float)) or value < 0:
            raise ValueError(f"weight {name!r} must be a non-negative number")
        weights[name] = float(value)
    version = str(payload.get("version") or "unversioned")
    return weights, version


def resolve_ranker(model_path: Path | None) -> Ranker:
    """Load a serialised linear ranker or return the deterministic baseline."""
    if model_path is None:
        return Ranker(notes=["No trained model configured; deterministic feature weighting in use."])
    path = Path(model_path)
    if not path.exists():
        return Ranker(
            notes=[f"Configured model {path} is missing; deterministic feature weighting in use."]
        )
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        weights, version = _read_weights(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        log.warning("ranking model could not be loaded: %s", exc)
        return Ranker(
            notes=[f"Configured model could not be loaded ({exc}); deterministic weighting in use."]
        )
    method = str(payload.get("method") or "linear-weights")
    return Ranker(
        weights=weights,
        method_label=f"Trained linear ranker {version} ({method})",
        model_version=version,
        notes=[f"Loaded local model {path.name}."],
        trained=True,
    )
