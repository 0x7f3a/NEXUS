"""Train and export the optional NEXUS linear ranking model.

Usage::

    python scripts/train_model.py --output nexus/recommender/models/ranking-v1.json

Requires the optional ML dependencies (``pip install -e '.[ml]'``). The export
is a small JSON weight vector; inference needs no ML libraries.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nexus.catalog.loader import load_catalog  # noqa: E402
from nexus.ml.dataset import load_seed_examples  # noqa: E402
from nexus.ml.evaluation import evaluate_weights  # noqa: E402
from nexus.ml.serialization import save_model  # noqa: E402
from nexus.ml.training import TrainingUnavailable, train_linear_ranker  # noqa: E402
from nexus.recommender.features import DEFAULT_WEIGHTS  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "nexus/recommender/models/ranking-v1.json")
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()

    catalog = load_catalog()
    examples = load_seed_examples()
    try:
        result = train_linear_ranker(catalog, examples)
    except TrainingUnavailable as exc:
        print(exc)
        return 1

    trained_metrics = evaluate_weights(catalog, examples, result.weights)
    baseline_metrics = evaluate_weights(catalog, examples, DEFAULT_WEIGHTS)
    result.metrics.update(
        {
            f"eval_{key}": value
            for key, value in trained_metrics.as_dict().items()
            if key != "examples"
        }
    )
    path = save_model(
        result,
        args.output,
        args.version,
        extra={
            "evaluation": {
                "note": "Metrics are measured on the same seed set used for training.",
                "trained": trained_metrics.as_dict(),
                "baseline": baseline_metrics.as_dict(),
            }
        },
    )
    print(f"wrote {path}")
    print(f"training AUC: {result.training_auc}")
    print(f"trained   : {trained_metrics.as_dict()}")
    print(f"baseline  : {baseline_metrics.as_dict()}")
    print("weights   : " + ", ".join(f"{k}={v:.3f}" for k, v in result.weights.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
