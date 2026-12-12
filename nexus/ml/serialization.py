"""Versioned serialisation of the linear ranking model."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from nexus.ml.training import TrainingResult


def _dataset_hash(weights: dict[str, float]) -> str:
    payload = json.dumps(weights, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def save_model(
    result: TrainingResult,
    path: Path,
    version: str,
    extra: dict[str, Any] | None = None,
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model_type": "linear-weights",
        "version": version,
        "method": "logistic-regression",
        "feature_names": result.feature_names,
        "weights": result.weights,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "training_examples": result.examples,
        "training_rows": result.rows,
        "metrics": result.metrics,
        "checksum": _dataset_hash(result.weights),
        "note": (
            "Trained on a small analyst-labelled seed set. Weights rank catalog fit, "
            "not real-world tool effectiveness."
        ),
        **(extra or {}),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def read_model_metadata(path: Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("model_type") != "linear-weights":
        raise ValueError("not a NEXUS linear ranking model")
    return payload
