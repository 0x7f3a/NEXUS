"""Local cache for downloaded ATT&CK snapshots."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from nexus.mitre.models import MitreIndex
from nexus.mitre.parser import MitreDataError, parse_snapshot, snapshot_payload

CACHE_FILENAME = "mitre-enterprise-attack.json"


class MitreCache:
    """Caches a validated technique index under the XDG cache directory."""

    def __init__(self, cache_dir: Path, ttl_days: int = 14) -> None:
        self.cache_dir = cache_dir
        self.ttl_days = ttl_days
        self.path = cache_dir / CACHE_FILENAME

    def exists(self) -> bool:
        return self.path.exists()

    def age_days(self) -> float | None:
        if not self.path.exists():
            return None
        modified = datetime.fromtimestamp(self.path.stat().st_mtime, tz=timezone.utc)
        return (datetime.now(timezone.utc) - modified).total_seconds() / 86400

    def is_fresh(self) -> bool:
        age = self.age_days()
        return age is not None and age <= max(0, self.ttl_days)

    def load(self) -> MitreIndex | None:
        if not self.path.exists():
            return None
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            return parse_snapshot(payload)
        except (OSError, json.JSONDecodeError, MitreDataError):
            return None

    def save(self, index: MitreIndex) -> Path:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        payload = snapshot_payload(index)
        payload["generated"] = datetime.now(timezone.utc).date().isoformat()
        self.path.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
        return self.path

    def clear(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass

    def expires_at(self) -> datetime | None:
        age = self.age_days()
        if age is None:
            return None
        return datetime.now(timezone.utc) + timedelta(days=max(0, self.ttl_days) - age)
