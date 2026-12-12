"""Compare the deterministic baseline with a trained ranking model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nexus.catalog.loader import load_catalog  # noqa: E402
from nexus.ml.dataset import load_seed_examples  # noqa: E402
from nexus.ml.evaluation import evaluate_weights  # noqa: E402
from nexus.recommender.features import DEFAULT_WEIGHTS  # noqa: E402
from nexus.recommender.ranking import resolve_ranker  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=ROOT / "nexus/recommender/models/ranking-v1.json")
    args = parser.parse_args()
    catalog = load_catalog()
    examples = load_seed_examples()
    ranker = resolve_ranker(args.model)
    print(f"resolved method: {ranker.method_label}")
    print(f"baseline  : {evaluate_weights(catalog, examples, DEFAULT_WEIGHTS).as_dict()}")
    print(f"model     : {evaluate_weights(catalog, examples, ranker.weights).as_dict()}")
    print("Metrics are measured on the labelled seed set; they are not generalisation estimates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
