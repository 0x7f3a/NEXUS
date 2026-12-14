"""Feature extraction used by the recommendation engine."""

from __future__ import annotations

from nexus.core.models import GraphNode, NodeCategory
from nexus.recommender.features import (
    DEFAULT_WEIGHTS,
    FeatureExtractor,
    cosine,
    current_host_platform,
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


def test_host_platform_is_a_catalog_name():
    assert current_host_platform() in {"linux", "windows", "macos", "any"}


def test_platform_match_uses_the_machine_that_runs_the_tool(catalog):
    extractor = FeatureExtractor(catalog.tools, host_platform="linux")
    node = _node()
    node.operating_system = "windows"
    assert extractor.extract(node, catalog.get("ffuf"), set()).platform_match == 1.0
    assert extractor.extract(node, catalog.get("pingcastle"), set()).platform_match == 0.0


def test_platform_match_ignores_the_stage_target_os(catalog):
    extractor = FeatureExtractor(catalog.tools, host_platform="linux")
    node = _node()
    linux_target = extractor.extract(node, catalog.get("ffuf"), set()).platform_match
    node.operating_system = "windows"
    windows_target = extractor.extract(node, catalog.get("ffuf"), set()).platform_match
    assert linux_target == windows_target == 1.0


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
