"""Feature extraction used by the recommendation engine."""

from __future__ import annotations

from nexus.core.models import GraphNode, NodeCategory
from nexus.recommender.features import (
    DEFAULT_WEIGHTS,
    FeatureExtractor,
    cosine,
    matched_capabilities,
    tokenize,
)


def _node() -> GraphNode:
    return GraphNode(
        name="Web content discovery",
        description="Enumerate hidden directories with a wordlist.",
        objectives="Find files and parameters on the staging web application.",
        category=NodeCategory.ENUMERATION,
        operating_system="linux",
        environment="web application",
        techniques=["T1595"],
    )


def test_tokenize_strips_stopwords_and_normalises():
    tokens = tokenize("Scanning the web servers for hidden files")
    assert "scan" in tokens or "scanning" in tokens
    assert "the" not in tokens
    assert "hidden" in tokens


def test_cosine_is_bounded():
    from collections import Counter

    assert cosine(Counter(), Counter()) == 0.0
    assert 0.0 <= cosine(Counter({"a": 1}), Counter({"a": 1})) <= 1.0


def test_features_are_bounded(catalog):
    extractor = FeatureExtractor(catalog.tools)
    tool = catalog.get("ffuf")
    features = extractor.extract(_node(), tool, {NodeCategory.ENUMERATION})
    assert features.category_match == 1.0
    assert features.platform_match == 1.0
    assert features.technique_overlap == 1.0
    assert features.objective_similarity > 0
    assert features.neighbour_affinity == 1.0
    for name in features.names:
        assert 0.0 <= getattr(features, name) <= 1.0
    assert set(features.as_dict()) == set(DEFAULT_WEIGHTS)


def test_platform_mismatch(catalog):
    extractor = FeatureExtractor(catalog.tools)
    node = _node()
    node.operating_system = "linux"
    features = extractor.extract(node, catalog.get("pingcastle"), set())
    assert features.platform_match == 0.0


def test_matched_capabilities(catalog):
    matched = matched_capabilities(_node(), catalog.get("ffuf"))
    assert any("discovery" in capability for capability in matched)


def test_scores_are_repeatable(catalog):
    from nexus.recommender.baseline import score_features

    extractor = FeatureExtractor(catalog.tools)
    tool = catalog.get("nmap")
    first = extractor.extract(_node(), tool, set())
    second = extractor.extract(_node(), tool, set())
    assert score_features(first) == score_features(second)
