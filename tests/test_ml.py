"""Optional ranking-model dataset and evaluation."""

from __future__ import annotations

import pytest

from nexus.ml.dataset import build_training_rows, load_seed_examples
from nexus.ml.evaluation import evaluate_weights
from nexus.recommender.features import DEFAULT_WEIGHTS


def test_seed_dataset_is_valid():
    examples = load_seed_examples()
    assert len(examples) >= 20
    for example in examples:
        assert example.node.name
        assert example.node.category is not None
        assert example.preferred_tools


def test_training_rows_have_labels(catalog):
    examples = load_seed_examples()
    rows, labels, groups, names, baselines = build_training_rows(catalog, examples)
    assert len(rows) == len(examples) * len(catalog.tools)
    assert len(labels) == len(rows)
    assert sum(labels) > 0
    assert sum(labels) < len(labels)
    assert len(names) == len(rows[0])
    assert len(groups) == len(rows)
    assert all(0 <= value <= 1 for value in baselines)


def test_baseline_evaluation_metrics(catalog):
    examples = load_seed_examples()
    metrics = evaluate_weights(catalog, examples, DEFAULT_WEIGHTS)
    assert metrics.examples == len(examples)
    assert 0 <= metrics.precision_at_3 <= 1
    assert 0 < metrics.mean_reciprocal_rank <= 1
    assert 0 < metrics.coverage <= 1


def test_training_produces_normalised_weights(catalog):
    pytest.importorskip("sklearn")
    from nexus.ml.training import train_linear_ranker

    result = train_linear_ranker(catalog, load_seed_examples())
    assert abs(sum(result.weights.values()) - 1.0) < 1e-4
    assert 0 <= result.training_auc <= 1
    assert set(result.weights) == set(DEFAULT_WEIGHTS)


def test_serialization_roundtrip(catalog, tmp_path):
    pytest.importorskip("sklearn")
    from nexus.ml.serialization import read_model_metadata, save_model
    from nexus.ml.training import train_linear_ranker

    result = train_linear_ranker(catalog, load_seed_examples())
    path = save_model(result, tmp_path / "model.json", version="test")
    payload = read_model_metadata(path)
    assert payload["version"] == "test"
    assert payload["model_type"] == "linear-weights"
    assert payload["metrics"]
