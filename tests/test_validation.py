"""Project validation rules."""

from __future__ import annotations

from nexus.core.models import GraphNode, NodeCategory, NodeStatus, Project
from nexus.core.validation import validate_project


def test_empty_project_is_invalid():
    report = validate_project(Project(name="Empty"))
    assert report.is_valid is False
    assert any(issue.code == "graph.empty" for issue in report.errors)


def test_empty_project_name_is_error(project):
    project.name = "   "
    report = validate_project(project)
    assert any(issue.code == "project.name" for issue in report.errors)


def test_unknown_technique_warns(project):
    project.nodes[0].techniques = ["T9999"]
    report = validate_project(project, known_techniques={"T1595"})
    assert any(issue.code == "mitre.unknown" for issue in report.warnings)


def test_draft_and_context_warnings():
    project = Project(name="Warnings")
    node = project.add_node(GraphNode(name="", status=NodeStatus.DRAFT))
    report = validate_project(project)
    codes = {issue.code for issue in report.issues}
    assert "node.name" in codes
    assert "node.context" in codes
    assert "node.draft" in codes


def test_duplicate_names_warn():
    project = Project(name="Duplicates")
    project.add_node(GraphNode(name="Scan", category=NodeCategory.RECONNAISSANCE))
    project.add_node(GraphNode(name="scan", category=NodeCategory.RECONNAISSANCE))
    report = validate_project(project)
    assert any(issue.code == "node.duplicate_name" for issue in report.warnings)


def test_valid_graph_has_no_errors(project):
    report = validate_project(project, known_techniques={"T1595"})
    assert report.is_valid is True
    assert report.to_dict()["errors"] == 0


def test_cycles_are_reported_as_information():
    project = Project(name="Cycle")
    a = project.add_node(GraphNode(name="a"))
    b = project.add_node(GraphNode(name="b"))
    from nexus.core.models import GraphEdge

    project.add_edge(GraphEdge(source=a.id, target=b.id))
    project.add_edge(GraphEdge(source=b.id, target=a.id))
    report = validate_project(project)
    assert any(issue.code == "graph.cycle" for issue in report.issues)
    assert report.is_valid is True
