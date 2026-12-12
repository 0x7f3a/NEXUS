"""Structured JSON report generation."""

from __future__ import annotations

import json
from pathlib import Path

from nexus.core.analysis import AnalysisResult
from nexus.core.models import Project


def build_report_payload(project: Project, analysis: AnalysisResult) -> dict[str, object]:
    return {
        "application": "NEXUS",
        "document": "assessment-report",
        "advisory_only": True,
        "disclaimer": (
            "This report contains planning recommendations only. No tool was installed, "
            "started or executed by NEXUS."
        ),
        "project": {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "created_at": project.created_at.isoformat(),
            "updated_at": project.updated_at.isoformat(),
        },
        "method": analysis.method,
        "semantic_method": analysis.semantic_method,
        "generated_at": analysis.generated_at,
        "validation": analysis.validation,
        "statistics": analysis.statistics,
        "nodes": [
            {
                "id": node.id,
                "name": node.display_name,
                "description": node.description,
                "category": node.category.label,
                "objectives": node.objectives,
                "operating_system": node.operating_system,
                "environment": node.environment,
                "techniques": node.techniques,
                "evidence": node.evidence,
                "notes": node.notes,
                "status": node.status.value,
            }
            for node in project.nodes
        ],
        "relationships": [
            {
                "id": edge.id,
                "source": edge.source,
                "source_name": project.node(edge.source).display_name if project.node(edge.source) else "",
                "target": edge.target,
                "target_name": project.node(edge.target).display_name if project.node(edge.target) else "",
                "label": edge.label,
            }
            for edge in project.edges
        ],
        "techniques": sorted({technique for node in project.nodes for technique in node.techniques}),
        "recommendations": analysis.to_dict()["nodes"],
        "notes": analysis.notes,
    }


def format_json_report(project: Project, analysis: AnalysisResult) -> str:
    return json.dumps(build_report_payload(project, analysis), indent=2, ensure_ascii=False) + "\n"


def write_json_report(project: Project, analysis: AnalysisResult, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(format_json_report(project, analysis), encoding="utf-8")
    return path
