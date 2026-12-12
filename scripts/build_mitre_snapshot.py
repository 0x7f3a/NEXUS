"""Build NEXUS' compact MITRE ATT&CK technique snapshot from official STIX data.

The bundled snapshot keeps NEXUS usable offline without shipping the ~55 MB
STIX bundle. Usage::

    python scripts/build_mitre_snapshot.py path/to/enterprise-attack.json

The input file is the official enterprise ATT&CK STIX bundle published at
https://github.com/mitre-attack/attack-stix-data. Only technique identifiers,
names, tactics and truncated descriptions are retained.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "nexus" / "mitre" / "data" / "enterprise-attack.json"
DESCRIPTION_LIMIT = 700


def build(source: Path) -> dict[str, object]:
    bundle = json.loads(source.read_text(encoding="utf-8"))
    techniques: list[dict[str, object]] = []
    for obj in bundle.get("objects", []):
        if not isinstance(obj, dict) or obj.get("type") != "attack-pattern":
            continue
        if obj.get("revoked") or obj.get("x_mitre_deprecated"):
            continue
        attack_id = ""
        url = ""
        for ref in obj.get("external_references", []) or []:
            if ref.get("source_name") == "mitre-attack":
                attack_id = str(ref.get("external_id") or "")
                url = str(ref.get("url") or "")
                break
        if not attack_id:
            continue
        tactics = [
            str(phase.get("phase_name"))
            for phase in obj.get("kill_chain_phases", []) or []
            if phase.get("kill_chain_name") == "mitre-attack" and phase.get("phase_name")
        ]
        description = " ".join(str(obj.get("description") or "").split())
        if len(description) > DESCRIPTION_LIMIT:
            description = description[: DESCRIPTION_LIMIT - 1].rstrip() + "…"
        techniques.append(
            {
                "id": attack_id,
                "name": str(obj.get("name") or attack_id),
                "tactics": tactics,
                "description": description,
                "url": url,
                "deprecated": False,
            }
        )
    techniques.sort(key=lambda item: item["id"])
    return {
        "source": "MITRE ATT&CK Enterprise (official attack-stix-data)",
        "source_url": "https://github.com/mitre-attack/attack-stix-data",
        "generated": date.today().isoformat(),
        "count": len(techniques),
        "techniques": techniques,
    }


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) != 1:
        print("usage: build_mitre_snapshot.py PATH_TO_ENTERPRISE_ATTACK_JSON")
        return 2
    payload = build(Path(argv[0]))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT} ({payload['count']} techniques)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
