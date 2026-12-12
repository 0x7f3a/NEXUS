"""The DONE analysis workflow."""

from __future__ import annotations

from nexus.core.analysis import analyze_project, graph_statistics
from nexus.core.graph_engine import GraphEngine


def test_analysis_collects_statistics(project, catalog, settings, mitre):
    result = analyze_project(project, catalog, settings, mitre=mitre)
    assert result.project_id == project.id
    assert result.method == "Deterministic baseline"
    assert result.statistics["nodes"] == 2
    assert result.statistics["edges"] == 1
    assert result.statistics["max_depth"] == 1
    assert result.statistics["has_cycle"] is False
    assert result.validation["valid"] is True
    assert result.recommendation_count > 0
    assert len(result.nodes) == len(project.nodes)
    assert result.to_dict()["advisory_only"] is True


def test_analysis_without_techniques_still_recommends(project, catalog, settings, mitre):
    for node in project.nodes:
        node.techniques = []
    result = analyze_project(project, catalog, settings, mitre=mitre)
    assert result.recommendation_count > 0


def test_graph_statistics_categories(project):
    stats = graph_statistics(project, GraphEngine(project))
    assert stats["categories"] == {"Enumeration": 1, "Vulnerability Assessment": 1}
    assert stats["isolated"] == 0


def test_empty_project_analysis_has_validation_error(catalog, settings, mitre):
    from nexus.core.models import Project

    project = Project(name="Empty")
    result = analyze_project(project, catalog, settings, mitre=mitre)
    assert result.validation["valid"] is False
    assert result.nodes == []
