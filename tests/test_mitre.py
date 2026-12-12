"""MITRE ATT&CK parsing, caching and lookup."""

from __future__ import annotations

import json

import pytest

from nexus.mitre.cache import MitreCache
from nexus.mitre.parser import MitreDataError, parse_snapshot, parse_stix


def _stix_bundle() -> dict:
    return {
        "objects": [
            {
                "type": "attack-pattern",
                "name": "Network Service Discovery",
                "description": "Adversaries may attempt to get a listing of services running on remote hosts.",
                "kill_chain_phases": [
                    {"kill_chain_name": "mitre-attack", "phase_name": "discovery"}
                ],
                "external_references": [
                    {
                        "source_name": "mitre-attack",
                        "external_id": "T1046",
                        "url": "https://attack.mitre.org/techniques/T1046",
                    }
                ],
            },
            {
                "type": "attack-pattern",
                "revoked": True,
                "name": "Revoked technique",
                "external_references": [{"source_name": "mitre-attack", "external_id": "T0000"}],
            },
            {"type": "malware", "name": "Not a technique"},
        ]
    }


def test_parse_stix_extracts_active_techniques():
    index = parse_stix(_stix_bundle())
    assert len(index.techniques) == 1
    technique = index.get("T1046")
    assert technique is not None
    assert technique.name == "Network Service Discovery"
    assert technique.tactics == ["discovery"]
    assert technique.url.startswith("https://attack.mitre.org/techniques/T1046")


def test_parse_stix_rejects_bad_payload():
    with pytest.raises(MitreDataError):
        parse_stix({"objects": []})
    with pytest.raises(MitreDataError):
        parse_stix({"objects": "nope"})


def test_snapshot_requires_techniques():
    with pytest.raises(MitreDataError):
        parse_snapshot({"techniques": []})


def test_bundled_snapshot_is_available(mitre):
    assert len(mitre.techniques) > 500
    assert mitre.contains("T1046")
    assert mitre.get("T1595").name == "Active Scanning"


def test_search_and_tactics(mitre):
    results = mitre.search("credential")
    assert results
    assert all("credential" in (t.name + t.description).lower() for t in results)
    assert "discovery" in mitre.tactics()


def test_cache_roundtrip(tmp_path, mitre):
    cache = MitreCache(tmp_path, ttl_days=7)
    assert cache.load() is None
    cache.save(mitre)
    assert cache.exists()
    assert cache.is_fresh()
    loaded = cache.load()
    assert loaded is not None
    assert len(loaded.techniques) == len(mitre.techniques)
    cache.clear()
    assert cache.load() is None


def test_corrupt_cache_loads_none(tmp_path):
    cache = MitreCache(tmp_path)
    cache.path.write_text("{broken", encoding="utf-8")
    assert cache.load() is None


def test_snapshot_json_has_no_duplicate_ids(mitre):
    ids = [technique.id for technique in mitre.techniques]
    assert len(ids) == len(set(ids))
