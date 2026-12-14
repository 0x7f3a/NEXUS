"""Recommendation fusion, explanations and limits."""

from __future__ import annotations

from nexus.config.settings import Settings
from nexus.core.models import GraphNode, NodeCategory
from nexus.recommender.engine import RecommendationEngine


def _engine(catalog, settings, **kwargs) -> RecommendationEngine:
    return RecommendationEngine(catalog, settings, **kwargs)


def test_recommendations_are_relevant(catalog, settings):
    node = GraphNode(
        name="Content discovery",
        category=NodeCategory.ENUMERATION,
        description="Enumerate directories on the staging web application.",
        objectives="Find hidden files with an approved wordlist.",
        operating_system="linux",
        environment="web application",
        techniques=["T1595"],
    )
    result = _engine(catalog, settings).recommend_for_node(node)
    assert result.recommendations
    top_ids = [rec.tool_id for rec in result.recommendations[:3]]
    assert "ffuf" in top_ids
    top = result.recommendations[0]
    assert top.reasons
    assert top.score > 0
    assert top.platform_compatible is True
    assert top.prerequisites
    assert top.limitations
    assert sum(top.score_breakdown.values()) > 0
    assert 0 <= top.score <= 1


def test_recommendation_count_respects_settings(catalog):
    settings = Settings()
    settings.max_recommendations_per_node = 2
    node = GraphNode(name="TLS", category=NodeCategory.VULNERABILITY_ASSESSMENT)
    result = _engine(catalog, settings).recommend_for_node(node)
    assert len(result.recommendations) <= 2
    assert [rec.rank for rec in result.recommendations] == list(
        range(1, len(result.recommendations) + 1)
    )


def test_minimum_score_filters(catalog):
    settings = Settings()
    settings.min_recommendation_score = 0.95
    node = GraphNode(name="Generic stage", category=NodeCategory.CUSTOM)
    result = _engine(catalog, settings).recommend_for_node(node)
    assert result.recommendations == []


def test_platform_compatibility_is_reported(catalog, settings):
    node = GraphNode(
        name="Domain posture",
        category=NodeCategory.VULNERABILITY_ASSESSMENT,
        description="Review Active Directory configuration risk.",
        objectives="Score domain configuration weaknesses.",
        operating_system="windows",
        environment="active directory",
        techniques=["T1482"],
    )
    result = _engine(catalog, settings, host_platform="windows").recommend_for_node(node)
    by_id = {rec.tool_id: rec for rec in result.recommendations}
    assert "pingcastle" in by_id
    assert by_id["pingcastle"].platform_compatible is True
    assert any("this machine" in reason for reason in by_id["pingcastle"].reasons)


def test_windows_only_tool_is_flagged_on_a_linux_machine(catalog, settings):
    node = GraphNode(
        name="Domain posture",
        category=NodeCategory.VULNERABILITY_ASSESSMENT,
        description="Review Active Directory configuration risk.",
        objectives="Score domain configuration weaknesses.",
        operating_system="windows",
        environment="active directory",
        techniques=["T1482"],
    )
    result = _engine(catalog, settings, host_platform="linux").recommend_for_node(node)
    pingcastle = next(rec for rec in result.recommendations if rec.tool_id == "pingcastle")
    assert pingcastle.platform_compatible is False
    assert any("linux" in reason for reason in pingcastle.reasons)


def test_default_cutoff_hides_weak_matches(catalog):
    settings = Settings()
    assert settings.min_recommendation_score == 0.30
    node = GraphNode(name="Generic stage", category=NodeCategory.CUSTOM)
    result = _engine(catalog, settings).recommend_for_node(node)
    assert all(rec.score >= settings.min_recommendation_score for rec in result.recommendations)


def test_alternatives_do_not_include_self(catalog, settings):
    node = GraphNode(name="Web scan", category=NodeCategory.VULNERABILITY_ASSESSMENT)
    result = _engine(catalog, settings).recommend_for_node(node)
    for rec in result.recommendations:
        assert all(alt["id"] != rec.tool_id for alt in rec.alternatives)


def test_alternatives_stay_above_the_cutoff(catalog):
    settings = Settings()
    settings.min_recommendation_score = 0.45
    node = GraphNode(name="Web scan", category=NodeCategory.VULNERABILITY_ASSESSMENT)
    result = _engine(catalog, settings).recommend_for_node(node)
    for rec in result.recommendations:
        assert all(alt["score"] >= settings.min_recommendation_score for alt in rec.alternatives)


def test_method_is_labelled_baseline(catalog, settings):
    result = _engine(catalog, settings)
    assert result.method_label == "Deterministic baseline"
    assert "Token-overlap" in result.semantic_label


def test_mitre_overlap_is_explained(catalog, settings, mitre):
    node = GraphNode(
        name="Service discovery",
        category=NodeCategory.RECONNAISSANCE,
        description="Enumerate services on authorised hosts.",
        objectives="Identify open ports and service versions.",
        operating_system="linux",
        environment="internal network",
        techniques=["T1046"],
    )
    result = _engine(catalog, settings, mitre=mitre).recommend_for_node(node)
    nmap = next(rec for rec in result.recommendations if rec.tool_id == "nmap")
    assert any(item["id"] == "T1046" for item in nmap.matched_techniques)
    assert any("T1046" in reason for reason in nmap.reasons)


def test_neighbour_context_adds_signal(catalog, settings):
    node = GraphNode(name="Web scan", category=NodeCategory.VULNERABILITY_ASSESSMENT)
    without = _engine(catalog, settings).recommend_for_node(node)
    with_context = _engine(catalog, settings).recommend_for_node(
        node, {NodeCategory.VULNERABILITY_ASSESSMENT, NodeCategory.ENUMERATION}
    )
    assert with_context.signals["neighbours"] == 2
    assert without.signals["neighbours"] == 0
