"""Tool catalog loading and metadata validation."""

from __future__ import annotations

import json

import pytest

from nexus.catalog.loader import load_catalog
from nexus.catalog.models import Tool
from nexus.catalog.validator import CatalogError, validate_catalog_payload
from nexus.core.models import NodeCategory


def test_bundled_catalog_loads(catalog):
    assert len(catalog.tools) >= 20
    assert catalog.get("nmap") is not None
    assert catalog.get("ffuf").category == "Web Security Assessment"


def test_every_tool_has_documented_https_url(catalog):
    for tool in catalog.tools:
        assert tool.documentation_url.startswith("https://")
        assert tool.capabilities
        assert tool.limitations
        assert tool.platforms


def test_search_and_filter(catalog):
    assert [tool.id for tool in catalog.search("fuzzer")] == ["ffuf"]
    web_tools = catalog.search("", "Web Security Assessment")
    assert {tool.id for tool in web_tools} >= {"burp-suite", "owasp-zap", "ffuf", "nikto"}
    assert catalog.search("does-not-exist") == []


def test_for_category(catalog):
    tools = catalog.for_category(NodeCategory.ENUMERATION)
    ids = {tool.id for tool in tools}
    assert {"nmap", "ffuf", "netexec"} <= ids


def test_platform_support(catalog):
    pingcastle = catalog.get("pingcastle")
    assert pingcastle.supports("windows") is True
    assert pingcastle.supports("linux") is False
    assert catalog.get("nmap").supports("any") is True


def test_platform_validation_rejects_unknown():
    with pytest.raises(ValueError):
        Tool(
            id="x",
            name="X",
            category="Test",
            description="Test tool",
            capabilities=["test"],
            platforms=["beos"],
            node_categories=[NodeCategory.CUSTOM],
            documentation_url="https://example.org",
        )


def test_documentation_url_requires_https():
    with pytest.raises(ValueError):
        Tool(
            id="x",
            name="X",
            category="Test",
            description="Test tool",
            capabilities=["test"],
            platforms=["linux"],
            node_categories=[NodeCategory.CUSTOM],
            documentation_url="http://example.org",
        )


def test_loader_rejects_missing_fields(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps({"tools": [{"id": "x"}]}), encoding="utf-8")
    with pytest.raises(CatalogError):
        load_catalog(path)


def test_loader_rejects_duplicate_ids(tmp_path, catalog):
    payload = json.loads(catalog.model_dump_json())
    payload["tools"].append(payload["tools"][0])
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(CatalogError):
        load_catalog(path)


def test_payload_validator_requires_tools():
    with pytest.raises(CatalogError):
        validate_catalog_payload({"tools": []})
    with pytest.raises(CatalogError):
        validate_catalog_payload({"tools": [{"id": "x"}]})
