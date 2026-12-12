"""Ranking model loading and honest fallback behaviour."""

from __future__ import annotations

import json

import pytest

from nexus.recommender.features import DEFAULT_WEIGHTS
from nexus.recommender.ranking import BASELINE_LABEL, resolve_ranker


def test_no_model_uses_baseline():
    ranker = resolve_ranker(None)
    assert ranker.method_label == BASELINE_LABEL
    assert ranker.trained is False
    assert ranker.weights == DEFAULT_WEIGHTS
    assert ranker.notes


def test_missing_file_falls_back(tmp_path):
    ranker = resolve_ranker(tmp_path / "missing.json")
    assert ranker.trained is False
    assert ranker.method_label == BASELINE_LABEL
    assert "missing" in ranker.notes[0]


def test_valid_model_is_labelled(tmp_path):
    weights = {name: 1.0 for name in DEFAULT_WEIGHTS}
    path = tmp_path / "model.json"
    path.write_text(
        json.dumps(
            {
                "model_type": "linear-weights",
                "version": "test-v1",
                "method": "logistic-regression",
                "weights": weights,
            }
        ),
        encoding="utf-8",
    )
    ranker = resolve_ranker(path)
    assert ranker.trained is True
    assert "test-v1" in ranker.method_label
    assert ranker.model_version == "test-v1"


def test_invalid_json_falls_back(tmp_path):
    path = tmp_path / "model.json"
    path.write_text("{broken", encoding="utf-8")
    ranker = resolve_ranker(path)
    assert ranker.trained is False
    assert ranker.method_label == BASELINE_LABEL


def test_negative_weights_are_rejected(tmp_path):
    weights = {name: 1.0 for name in DEFAULT_WEIGHTS}
    weights["category_match"] = -2
    path = tmp_path / "model.json"
    path.write_text(
        json.dumps({"model_type": "linear-weights", "weights": weights}), encoding="utf-8"
    )
    ranker = resolve_ranker(path)
    assert ranker.trained is False


def test_unsupported_model_type_is_rejected(tmp_path):
    path = tmp_path / "model.json"
    path.write_text(
        json.dumps({"model_type": "neural-magic", "weights": {}}), encoding="utf-8"
    )
    assert resolve_ranker(path).trained is False
