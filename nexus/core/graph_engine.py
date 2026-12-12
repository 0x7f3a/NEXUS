"""Graph engine: NetworkX algorithms over a :class:`~nexus.core.models.Project`."""

from __future__ import annotations

from collections.abc import Iterable

import networkx as nx

from nexus.core.models import GraphEdge, GraphNode, Project


class GraphEngine:
    """Thin, GUI-independent graph layer.

    The project models stay the source of truth; NetworkX provides traversal and
    structural analysis. Every call rebuilds the view so the two never diverge.
    """

    def __init__(self, project: Project) -> None:
        self.project = project

    # -- construction ----------------------------------------------------
    def to_networkx(self) -> nx.DiGraph:
        graph = nx.DiGraph()
        for node in self.project.nodes:
            graph.add_node(node.id, category=node.category.value, name=node.name)
        for edge in self.project.edges:
            graph.add_edge(edge.source, edge.target, label=edge.label, id=edge.id)
        return graph

    # -- structure -------------------------------------------------------
    def node_count(self) -> int:
        return len(self.project.nodes)

    def edge_count(self) -> int:
        return len(self.project.edges)

    def neighbours(self, node_id: str) -> list[str]:
        graph = self.to_networkx()
        if node_id not in graph:
            return []
        return sorted(set(graph.predecessors(node_id)) | set(graph.successors(node_id)))

    def parents(self, node_id: str) -> list[GraphNode]:
        graph = self.to_networkx()
        if node_id not in graph:
            return []
        return [
            node
            for node in (self.project.node(parent) for parent in graph.predecessors(node_id))
            if node is not None
        ]

    def children(self, node_id: str) -> list[GraphNode]:
        graph = self.to_networkx()
        if node_id not in graph:
            return []
        return [
            node
            for node in (self.project.node(child) for child in graph.successors(node_id))
            if node is not None
        ]

    def roots(self) -> list[GraphNode]:
        graph = self.to_networkx()
        return [
            node
            for node in (self.project.node(item) for item in graph.nodes if graph.in_degree(item) == 0)
            if node is not None
        ]

    def leaves(self) -> list[GraphNode]:
        graph = self.to_networkx()
        return [
            node
            for node in (self.project.node(item) for item in graph.nodes if graph.out_degree(item) == 0)
            if node is not None
        ]

    def isolated(self) -> list[GraphNode]:
        graph = self.to_networkx()
        return [
            node
            for node in (self.project.node(item) for item in graph.nodes if graph.degree(item) == 0)
            if node is not None
        ]

    def paths(self, source: str, target: str, limit: int = 25) -> list[list[str]]:
        graph = self.to_networkx()
        if source not in graph or target not in graph:
            return []
        found: list[list[str]] = []
        try:
            for path in nx.all_simple_paths(graph, source, target, cutoff=12):
                found.append(list(path))
                if len(found) >= limit:
                    break
        except nx.NetworkXNoPath:
            return []
        return found

    def has_cycle(self) -> bool:
        return not nx.is_directed_acyclic_graph(self.to_networkx())

    def depth_by_node(self) -> dict[str, int]:
        """Longest acyclic depth per node; handles cycles by ignoring back edges."""
        graph = self.to_networkx()
        depths: dict[str, int] = {}
        try:
            order = list(nx.topological_sort(graph))
        except nx.NetworkXUnfeasible:
            order = sorted(graph.nodes)
        for node_id in order:
            predecessors = [
                depths.get(parent, 0)
                for parent in graph.predecessors(node_id)
                if parent in depths
            ]
            depths[node_id] = (max(predecessors) + 1) if predecessors else 0
        return depths

    def relationship_context(self, node_id: str) -> dict[str, list[str]]:
        return {
            "parents": [node.display_name for node in self.parents(node_id)],
            "children": [node.display_name for node in self.children(node_id)],
        }

    # -- mutation helpers ------------------------------------------------
    def add_node(self, name: str = "New stage", category=None, position=None) -> GraphNode:
        node = GraphNode(name=name, category=category) if category else GraphNode(name=name)
        if position:
            node.x, node.y = position
        return self.project.add_node(node)

    def connect(self, source: str, target: str, label: str = "") -> GraphEdge:
        return self.project.add_edge(GraphEdge(source=source, target=target, label=label))

    def delete_nodes(self, node_ids: Iterable[str]) -> None:
        for node_id in list(node_ids):
            self.project.remove_node(node_id)
