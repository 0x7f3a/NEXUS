"""Portable project files and model rules."""

from __future__ import annotations

import json

import pytest

from nexus.core.models import GraphNode, Project
from nexus.storage.project_io import (
    ProjectFormatError,
    load_project_file,
    project_from_json,
    project_to_json,
    save_project_file,
)


def test_roundtrip_preserves_graph(project):
    text = project_to_json(project)
    restored = project_from_json(text)
    assert restored.id == project.id
    assert [node.name for node in restored.nodes] == [node.name for node in project.nodes]
    assert len(restored.edges) == 1


def test_invalid_json_is_rejected():
    with pytest.raises(ProjectFormatError):
        project_from_json("{not json")


def test_root_must_be_object():
    with pytest.raises(ProjectFormatError):
        project_from_json("[]")


def test_forbidden_keys_are_rejected():
    payload = Project(name="x").model_dump(mode="json")
    payload["eval"] = "rm -rf /"
    with pytest.raises(ProjectFormatError):
        project_from_json(json.dumps(payload))


def test_newer_schema_is_rejected():
    payload = Project(name="x").model_dump(mode="json")
    payload["schema_version"] = 99
    with pytest.raises(ProjectFormatError):
        project_from_json(json.dumps(payload))


def test_invalid_node_data_is_rejected():
    with pytest.raises(ProjectFormatError):
        project_from_json(json.dumps({"name": "x", "nodes": [{"name": "a", "category": "nonsense"}]}))


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(ProjectFormatError):
        load_project_file(tmp_path / "missing.nexus.json")


def test_save_and_load_file(project, tmp_path):
    target = tmp_path / "plan.nexus.json"
    save_project_file(project, target)
    assert target.exists()
    loaded = load_project_file(target)
    assert loaded.name == project.name
    assert len(loaded.nodes) == len(project.nodes)


def test_oversized_field_is_rejected_on_assignment():
    node = GraphNode(name="a")
    with pytest.raises(ValueError):
        node.description = "x" * 4001
    assert node.description == ""


def test_failed_save_keeps_the_previous_project_file(project, tmp_path, monkeypatch):
    target = tmp_path / "plan.nexus.json"
    save_project_file(project, target)
    original = target.read_text(encoding="utf-8")
    project.name = "Changed name"

    def fail_replace(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr("nexus.storage.atomic.os.replace", fail_replace)
    with pytest.raises(OSError):
        save_project_file(project, target)
    assert target.read_text(encoding="utf-8") == original
    assert [p.name for p in tmp_path.iterdir() if p.name.startswith(".plan.nexus.json.")] == []


def test_project_rejects_duplicate_nodes_from_json():
    payload = Project(name="x").model_dump(mode="json")
    node = GraphNode(name="a").model_dump(mode="json")
    payload["nodes"] = [node, node]
    with pytest.raises(ProjectFormatError):
        project_from_json(json.dumps(payload))
