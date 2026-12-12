"""JSON and Markdown report generation."""

from __future__ import annotations

import json

from nexus.core.analysis import analyze_project
from nexus.reporting.json_export import build_report_payload, format_json_report, write_json_report
from nexus.reporting.markdown_export import format_markdown_report, write_markdown_report


def _analysis(project, catalog, settings, mitre):
    return analyze_project(project, catalog, settings, mitre=mitre)


def test_json_report_structure(project, catalog, settings, mitre):
    analysis = _analysis(project, catalog, settings, mitre)
    payload = build_report_payload(project, analysis)
    assert payload["application"] == "NEXUS"
    assert payload["advisory_only"] is True
    assert "disclaimer" in payload
    assert payload["project"]["id"] == project.id
    assert len(payload["nodes"]) == len(project.nodes)
    assert len(payload["relationships"]) == len(project.edges)
    assert payload["recommendations"]
    assert payload["method"] == analysis.method
    parsed = json.loads(format_json_report(project, analysis))
    assert parsed["validation"]["valid"] is True


def test_markdown_report_contains_required_sections(project, catalog, settings, mitre):
    analysis = _analysis(project, catalog, settings, mitre)
    text = format_markdown_report(project, analysis)
    assert project.name in text
    assert "Graph overview" in text
    assert "Relationships" in text
    assert "Tool recommendations" in text
    assert "Validation" in text
    assert "advisory" in text.lower()
    assert "Deterministic baseline" in text
    assert project.nodes[0].display_name in text


def test_report_files_are_written(project, catalog, settings, mitre, tmp_path):
    analysis = _analysis(project, catalog, settings, mitre)
    json_path = write_json_report(project, analysis, tmp_path / "report.json")
    md_path = write_markdown_report(project, analysis, tmp_path / "report.md")
    assert json_path.stat().st_size > 500
    assert md_path.stat().st_size > 500
    assert "Recommendations are advisory" in md_path.read_text(encoding="utf-8")


def test_report_includes_limitations_and_prerequisites(project, catalog, settings, mitre):
    analysis = _analysis(project, catalog, settings, mitre)
    text = format_markdown_report(project, analysis)
    assert "Prerequisites" in text
    assert "Limitations" in text
    assert "Alternatives" in text
