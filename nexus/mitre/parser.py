"""Parse official MITRE ATT&CK STIX bundles and NEXUS snapshots."""

from __future__ import annotations

from typing import Any

from nexus.mitre.models import MitreIndex, Technique

DESCRIPTION_LIMIT = 700


class MitreDataError(ValueError):
    """Raised when ATT&CK data cannot be interpreted safely."""


def parse_stix(bundle: dict[str, Any], description_limit: int = DESCRIPTION_LIMIT) -> MitreIndex:
    """Extract active enterprise techniques from a STIX 2.1 bundle."""
    if not isinstance(bundle, dict) or not isinstance(bundle.get("objects"), list):
        raise MitreDataError("STIX bundle has no 'objects' list")
    techniques: list[Technique] = []
    for obj in bundle["objects"]:
        if not isinstance(obj, dict) or obj.get("type") != "attack-pattern":
            continue
        if obj.get("revoked") or obj.get("x_mitre_deprecated"):
            continue
        attack_id = ""
        url = ""
        for ref in obj.get("external_references") or []:
            if isinstance(ref, dict) and ref.get("source_name") == "mitre-attack":
                attack_id = str(ref.get("external_id") or "")
                url = str(ref.get("url") or "")
                break
        if not attack_id:
            continue
        tactics = [
            str(phase.get("phase_name"))
            for phase in (obj.get("kill_chain_phases") or [])
            if isinstance(phase, dict)
            and phase.get("kill_chain_name") == "mitre-attack"
            and phase.get("phase_name")
        ]
        description = " ".join(str(obj.get("description") or "").split())
        if len(description) > description_limit:
            description = description[: description_limit - 1].rstrip() + "…"
        try:
            techniques.append(
                Technique(
                    id=attack_id,
                    name=str(obj.get("name") or attack_id),
                    tactics=tactics,
                    description=description,
                    url=url or f"https://attack.mitre.org/techniques/{attack_id.replace('.', '/')}",
                )
            )
        except ValueError:
            continue
    if not techniques:
        raise MitreDataError("STIX bundle contains no usable ATT&CK techniques")
    techniques.sort(key=lambda item: item.id)
    return MitreIndex(
        source="MITRE ATT&CK Enterprise (official attack-stix-data)",
        source_url="https://github.com/mitre-attack/attack-stix-data",
        generated="",
        count=len(techniques),
        techniques=techniques,
    )


def parse_snapshot(payload: dict[str, Any]) -> MitreIndex:
    """Load and validate a NEXUS technique snapshot."""
    try:
        index = MitreIndex.model_validate(payload)
    except Exception as exc:
        raise MitreDataError(f"invalid technique snapshot: {exc}") from exc
    if not index.techniques:
        raise MitreDataError("technique snapshot is empty")
    index.count = len(index.techniques)
    return index


def snapshot_payload(index: MitreIndex) -> dict[str, Any]:
    payload = index.model_dump()
    payload["count"] = len(index.techniques)
    return payload
