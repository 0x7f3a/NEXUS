"""Core domain: project models, graph engine and validation.

``nexus.core.analysis`` is imported on demand because it depends on the catalog.
"""

from nexus.core.graph_engine import GraphEngine
from nexus.core.models import GraphEdge, GraphNode, NodeCategory, NodeStatus, Project
from nexus.core.validation import ValidationIssue, ValidationReport, validate_project

__all__ = [
    "GraphEdge",
    "GraphEngine",
    "GraphNode",
    "NodeCategory",
    "NodeStatus",
    "Project",
    "ValidationIssue",
    "ValidationReport",
    "validate_project",
]
