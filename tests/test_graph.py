"""Graph model and NetworkX engine behaviour."""

from __future__ import annotations

import pytest

from nexus.core.graph_engine import GraphEngine
from nexus.core.models import GraphEdge, GraphNode, NodeCategory, Project


def test_node_defaults_and_technique_normalisation():
    node = GraphNode(name="Test", techniques=["t1046", "T1046", "bad", "T1595"])
    assert node.techniques == ["T1046", "T1595"]
    assert node.category is NodeCategory.CUSTOM
    assert node.display_name == "Test"


def test_project_rejects_duplicate_ids():
    project = Project(name="x")
    node = GraphNode(name="a")
    project.add_node(node)
    with pytest.raises(ValueError):
        project.add_node(node)


def test_project_rejects_dangling_and_self_edges():
    project = Project(name="x")
    one = project.add_node(GraphNode(name="one"))
    with pytest.raises(ValueError):
        project.add_edge(GraphEdge(source=one.id, target="missing"))
    with pytest.raises(ValueError):
        project.add_edge(GraphEdge(source=one.id, target=one.id))


def test_duplicate_connection_is_rejected(project):
    source, target = project.edges[0].source, project.edges[0].target
    with pytest.raises(ValueError):
        project.add_edge(GraphEdge(source=source, target=target))


def test_removing_node_removes_connections(project):
    node_id = project.nodes[0].id
    project.remove_node(node_id)
    assert len(project.nodes) == 1
    assert project.edges == []
    assert project.node(node_id) is None


def test_engine_structure(project):
    engine = GraphEngine(project)
    first, second = project.nodes
    assert engine.node_count() == 2
    assert engine.parents(second.id)[0].id == first.id
    assert engine.children(first.id)[0].id == second.id
    assert [node.id for node in engine.roots()] == [first.id]
    assert [node.id for node in engine.leaves()] == [second.id]
    assert engine.paths(first.id, second.id) == [[first.id, second.id]]
    assert engine.has_cycle() is False
    assert engine.depth_by_node()[second.id] == 1
    assert engine.relationship_context(second.id)["parents"] == [first.display_name]


def test_cycle_detection():
    project = Project(name="loop")
    a = project.add_node(GraphNode(name="a"))
    b = project.add_node(GraphNode(name="b"))
    project.add_edge(GraphEdge(source=a.id, target=b.id))
    project.add_edge(GraphEdge(source=b.id, target=a.id))
    engine = GraphEngine(project)
    assert engine.has_cycle() is True
    assert len(engine.isolated()) == 0


def test_engine_connect_and_delete():
    project = Project(name="engine")
    engine = GraphEngine(project)
    a = engine.add_node("a", category=NodeCategory.RECONNAISSANCE, position=(10, 20))
    b = engine.add_node("b")
    edge = engine.connect(a.id, b.id, "then")
    assert edge.label == "then"
    assert (a.x, a.y) == (10, 20)
    engine.delete_nodes([a.id])
    assert len(project.nodes) == 1
    assert project.edges == []
