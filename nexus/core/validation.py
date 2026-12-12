"""Structural and metadata validation for assessment projects."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from nexus.core.graph_engine import GraphEngine
from nexus.core.models import TECHNIQUE_ID_PATTERN, NodeStatus, Project

Severity = Literal["error", "warning", "info"]


@dataclass(frozen=True)
class ValidationIssue:
    severity: Severity
    code: str
    message: str
    node_id: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "node_id": self.node_id,
        }


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)

    def add(self, severity: Severity, code: str, message: str, node_id: str | None = None) -> None:
        self.issues.append(ValidationIssue(severity, code, message, node_id))

    @property
    def errors(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, object]:
        return {
            "valid": self.is_valid,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [issue.to_dict() for issue in self.issues],
        }


def validate_project(
    project: Project,
    known_techniques: set[str] | None = None,
) -> ValidationReport:
    """Validate a project without executing or trusting external content."""
    report = ValidationReport()

    if not project.name.strip():
        report.add("error", "project.name", "The project name is empty.")

    if not project.nodes:
        report.add("error", "graph.empty", "The graph contains no stages. Add at least one node.")
        return report

    seen_names: dict[str, str] = {}
    for node in project.nodes:
        label = node.display_name
        if not node.name.strip():
            report.add("warning", "node.name", "A stage has no name.", node.id)
        lowered = label.lower()
        if lowered in seen_names:
            report.add(
                "warning",
                "node.duplicate_name",
                f"Stage name '{label}' is used more than once.",
                node.id,
            )
        seen_names[lowered] = node.id

        if not node.description.strip() and not node.objectives.strip():
            report.add(
                "warning",
                "node.context",
                f"'{label}' has no description or objectives, so recommendations are weaker.",
                node.id,
            )
        if node.status == NodeStatus.DRAFT:
            report.add(
                "info",
                "node.draft",
                f"'{label}' is still marked as draft.",
                node.id,
            )
        for technique in node.techniques:
            if not TECHNIQUE_ID_PATTERN.match(technique):
                report.add(
                    "error",
                    "mitre.format",
                    f"'{technique}' on '{label}' is not a valid ATT&CK identifier.",
                    node.id,
                )
            elif known_techniques is not None and technique not in known_techniques:
                report.add(
                    "warning",
                    "mitre.unknown",
                    f"Technique {technique} on '{label}' is not in the local ATT&CK snapshot.",
                    node.id,
                )

    graph = GraphEngine(project)
    for edge in project.edges:
        if project.node(edge.source) is None or project.node(edge.target) is None:
            report.add(
                "error",
                "edge.dangling",
                "A connection references a stage that does not exist.",
            )
        if edge.source == edge.target:
            report.add("error", "edge.self", "A stage is connected to itself.")

    if graph.has_cycle():
        report.add(
            "info",
            "graph.cycle",
            "The graph contains a cycle. Feedback loops are allowed in assessment plans.",
        )

    for node in graph.isolated():
        if len(project.nodes) > 1:
            report.add(
                "info",
                "node.isolated",
                f"'{node.display_name}' is not connected to any other stage.",
                node.id,
            )

    for node in project.nodes:
        if node.category.value == "custom" and not node.objectives.strip():
            report.add(
                "info",
                "node.custom",
                f"'{node.display_name}' uses the Custom category. Add objectives to guide matching.",
                node.id,
            )

    return report
