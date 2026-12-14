"""Domain models shared by the GUI, analysis and persistence layers."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = 1


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str = "") -> str:
    value = uuid.uuid4().hex[:12]
    return f"{prefix}{value}" if prefix else value


class NodeCategory(str, Enum):
    RECONNAISSANCE = "reconnaissance"
    ASSET_DISCOVERY = "asset_discovery"
    ENUMERATION = "enumeration"
    VULNERABILITY_ASSESSMENT = "vulnerability_assessment"
    INITIAL_ACCESS = "initial_access_assessment"
    PRIVILEGE_ESCALATION = "privilege_escalation_assessment"
    PERSISTENCE = "persistence_analysis"
    LATERAL_MOVEMENT = "lateral_movement_analysis"
    DEFENSE_EVASION = "defense_evasion_analysis"
    COLLECTION = "collection"
    IMPACT = "impact_assessment"
    DETECTION = "detection_validation"
    REMEDIATION = "remediation"
    CUSTOM = "custom"

    @property
    def label(self) -> str:
        return CATEGORY_LABELS[self]

    @classmethod
    def from_label(cls, label: str) -> "NodeCategory":
        for category, text in CATEGORY_LABELS.items():
            if text.lower() == label.strip().lower():
                return category
        return cls.CUSTOM


CATEGORY_LABELS: dict[NodeCategory, str] = {
    NodeCategory.RECONNAISSANCE: "Reconnaissance",
    NodeCategory.ASSET_DISCOVERY: "Asset Discovery",
    NodeCategory.ENUMERATION: "Enumeration",
    NodeCategory.VULNERABILITY_ASSESSMENT: "Vulnerability Assessment",
    NodeCategory.INITIAL_ACCESS: "Initial Access Assessment",
    NodeCategory.PRIVILEGE_ESCALATION: "Privilege Escalation Assessment",
    NodeCategory.PERSISTENCE: "Persistence Analysis",
    NodeCategory.LATERAL_MOVEMENT: "Lateral Movement Analysis",
    NodeCategory.DEFENSE_EVASION: "Defense Evasion Analysis",
    NodeCategory.COLLECTION: "Collection",
    NodeCategory.IMPACT: "Impact Assessment",
    NodeCategory.DETECTION: "Detection Validation",
    NodeCategory.REMEDIATION: "Remediation",
    NodeCategory.CUSTOM: "Custom",
}


class NodeStatus(str, Enum):
    DRAFT = "draft"
    DEFINED = "defined"
    REVIEWED = "reviewed"


TECHNIQUE_ID_PATTERN = re.compile(r"^T\d{4}(?:\.\d{3})?$")


class GraphNode(BaseModel):
    """One assessment stage in a project graph."""

    # Validate on assignment so an editor cannot write a value that the model
    # would refuse to load again (which made saved projects unreadable).
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    id: str = Field(default_factory=lambda: new_id("n-"), max_length=64)
    name: str = Field(default="", max_length=120)
    description: str = Field(default="", max_length=4000)
    category: NodeCategory = NodeCategory.CUSTOM
    objectives: str = Field(default="", max_length=2000)
    operating_system: str = Field(default="any", max_length=40)
    environment: str = Field(default="", max_length=120)
    techniques: list[str] = Field(default_factory=list, max_length=50)
    evidence: str = Field(default="", max_length=2000)
    notes: str = Field(default="", max_length=4000)
    status: NodeStatus = NodeStatus.DRAFT
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    x: float = 0.0
    y: float = 0.0

    @field_validator("techniques")
    @classmethod
    def _valid_techniques(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for raw in value:
            technique = raw.strip().upper()
            if TECHNIQUE_ID_PATTERN.match(technique) and technique not in cleaned:
                cleaned.append(technique)
        return cleaned

    @field_validator("operating_system")
    @classmethod
    def _normalise_os(cls, value: str) -> str:
        text = value.strip().lower()
        return text or "any"

    def touch(self) -> None:
        self.updated_at = utcnow()

    @property
    def display_name(self) -> str:
        return self.name.strip() or "Untitled node"


class GraphEdge(BaseModel):
    """Directed relationship between two assessment stages."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=lambda: new_id("e-"), max_length=64)
    source: str
    target: str
    label: str = Field(default="", max_length=80)
    created_at: datetime = Field(default_factory=utcnow)


class Project(BaseModel):
    """Portable project document, also written to SQLite as JSON."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    id: str = Field(default_factory=lambda: new_id("p-"), max_length=64)
    name: str = Field(default="Untitled project", max_length=120)
    description: str = Field(default="", max_length=4000)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _consistent(self) -> "Project":
        node_ids = {node.id for node in self.nodes}
        if len(node_ids) != len(self.nodes):
            raise ValueError("duplicate node identifiers")
        for edge in self.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                raise ValueError(f"edge {edge.id} references a missing node")
        return self

    # -- lookups ---------------------------------------------------------
    def node(self, node_id: str) -> GraphNode | None:
        return next((node for node in self.nodes if node.id == node_id), None)

    def edge(self, edge_id: str) -> GraphEdge | None:
        return next((edge for edge in self.edges if edge.id == edge_id), None)

    def edges_for(self, node_id: str) -> list[GraphEdge]:
        return [edge for edge in self.edges if node_id in (edge.source, edge.target)]

    def is_connected(self, source: str, target: str) -> bool:
        return any(edge.source == source and edge.target == target for edge in self.edges)

    # -- mutations -------------------------------------------------------
    def add_node(self, node: GraphNode) -> GraphNode:
        if any(existing.id == node.id for existing in self.nodes):
            raise ValueError(f"duplicate node id {node.id}")
        self.nodes.append(node)
        self.touch()
        return node

    def add_edge(self, edge: GraphEdge) -> GraphEdge:
        node_ids = {node.id for node in self.nodes}
        if edge.source not in node_ids or edge.target not in node_ids:
            raise ValueError("edge endpoints must exist")
        if edge.source == edge.target:
            raise ValueError("self connections are not supported")
        if self.is_connected(edge.source, edge.target):
            raise ValueError("connection already exists")
        self.edges.append(edge)
        self.touch()
        return edge

    def remove_node(self, node_id: str) -> None:
        self.nodes = [node for node in self.nodes if node.id != node_id]
        self.edges = [
            edge for edge in self.edges if node_id not in (edge.source, edge.target)
        ]
        self.touch()

    def remove_edge(self, edge_id: str) -> None:
        self.edges = [edge for edge in self.edges if edge.id != edge_id]
        self.touch()

    def touch(self) -> None:
        self.updated_at = utcnow()

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "updated_at": self.updated_at.isoformat(),
            "created_at": self.created_at.isoformat(),
        }
