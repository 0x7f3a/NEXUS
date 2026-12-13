"""Markdown assessment report generation."""

from __future__ import annotations

from pathlib import Path

from nexus.core.analysis import AnalysisResult
from nexus.core.models import Project


def _bullets(items: list[str], empty: str = "None recorded.") -> str:
    if not items:
        return empty
    return "\n".join(f"- {item}" for item in items)


def format_markdown_report(project: Project, analysis: AnalysisResult) -> str:
    stats = analysis.statistics
    validation = analysis.validation
    lines: list[str] = [
        f"# NEXUS assessment report — {project.name}",
        "",
        "> Recommendations are advisory. No tool was installed, started or executed by NEXUS.",
        "",
        f"- Project ID: `{project.id}`",
        f"- Created: {project.created_at.isoformat(timespec='seconds')}",
        f"- Last modified: {project.updated_at.isoformat(timespec='seconds')}",
        f"- Report generated: {analysis.generated_at}",
        f"- Recommendation method: **{analysis.method}**",
        f"- Semantic method: {analysis.semantic_method}",
        f"- Validation: {validation.get('errors', 0)} error(s), {validation.get('warnings', 0)} warning(s)",
        "",
    ]
    if project.description.strip():
        lines += ["## Project description", "", project.description.strip(), ""]

    lines += [
        "## Graph overview",
        "",
        f"- Nodes: {stats.get('nodes', 0)}",
        f"- Connections: {stats.get('edges', 0)}",
        f"- Entry stages: {stats.get('roots', 0)}",
        f"- Terminal stages: {stats.get('leaves', 0)}",
        f"- Isolated stages: {stats.get('isolated', 0)}",
        f"- Maximum depth: {stats.get('max_depth', 0)}",
        "",
    ]

    categories = stats.get("categories", {})
    if isinstance(categories, dict) and categories:
        lines += ["## Stage categories", ""]
        lines += [f"- {name}: {count}" for name, count in categories.items()]
        lines.append("")

    lines += ["## Stages", ""]
    for node in project.nodes:
        lines += [
            f"### {node.display_name} — {node.category.label}",
            "",
            f"- Identifier: `{node.id}`",
            f"- Status: {node.status.value}",
            f"- Operating system: {node.operating_system}",
            f"- Environment: {node.environment or 'not set'}",
            f"- ATT&CK techniques: {', '.join(node.techniques) if node.techniques else 'none'}",
            "",
        ]
        if node.description.strip():
            lines += ["**Description**", "", node.description.strip(), ""]
        if node.objectives.strip():
            lines += ["**Objectives**", "", node.objectives.strip(), ""]
        if node.evidence.strip():
            lines += ["**Evidence references**", "", node.evidence.strip(), ""]
        if node.notes.strip():
            lines += ["**Notes**", "", node.notes.strip(), ""]

    lines += ["## Relationships", ""]
    if project.edges:
        for edge in project.edges:
            source = project.node(edge.source)
            target = project.node(edge.target)
            label = f" — {edge.label}" if edge.label else ""
            lines.append(
                f"- {source.display_name if source else edge.source} → "
                f"{target.display_name if target else edge.target}{label}"
            )
    else:
        lines.append("No connections defined.")
    lines.append("")

    lines += ["## Validation", ""]
    issues = validation.get("issues", [])
    if isinstance(issues, list) and issues:
        for issue in issues:
            severity = str(issue.get("severity", "info")).upper()
            message = issue.get("message", "")
            lines.append(f"- **{severity}** {message}")
    else:
        lines.append("No validation issues.")
    lines.append("")

    lines += ["## Tool recommendations", ""]
    for node_result in analysis.nodes:
        lines += [f"### {node_result.node_name} — {node_result.category}", ""]
        if not node_result.recommendations:
            lines += [
                "No catalog tool reached the configured relevance threshold. "
                "Add objectives, a description or ATT&CK techniques to improve matching.",
                "",
            ]
            continue
        for rec in node_result.recommendations:
            lines += [
                f"#### {rec.rank}. {rec.name} — score {rec.score:.2f}",
                "",
                f"- Category: {rec.category}",
                f"- Runs on this machine: {'yes' if rec.platform_compatible else 'no'}",
                f"- Documentation: {rec.documentation_url}",
                "",
                rec.description,
                "",
                "**Why this tool**",
                "",
                _bullets(rec.reasons),
                "",
                "**Matching capabilities**",
                "",
                _bullets(rec.matched_capabilities),
                "",
                "**Matched ATT&CK techniques**",
                "",
                _bullets(
                    [f"{item['id']} {item['name']}".strip() for item in rec.matched_techniques],
                    "None directly matched.",
                ),
                "",
                "**Prerequisites**",
                "",
                _bullets(rec.prerequisites),
                "",
                "**Limitations**",
                "",
                _bullets(rec.limitations),
                "",
                "**Alternatives**",
                "",
                _bullets(
                    [f"{item['name']} ({item['category']}, score {item['score']})" for item in rec.alternatives],
                    "No close alternative in the catalog.",
                ),
                "",
            ]

    lines += ["## Notes", ""]
    lines += [f"- {note}" for note in analysis.notes]
    lines += [
        "",
        "---",
        "",
        "NEXUS — Attack Path Intelligence Platform · 0x7f3a · MIT License",
        "",
    ]
    return "\n".join(lines)


def write_markdown_report(project: Project, analysis: AnalysisResult, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(format_markdown_report(project, analysis), encoding="utf-8")
    return path
