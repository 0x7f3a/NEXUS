"""MITRE ATT&CK access with a bundled snapshot, local cache and optional refresh."""

from __future__ import annotations

import json
import logging
import urllib.request
from importlib import resources
from pathlib import Path

from nexus.config.settings import MITRE_DATASET_URL
from nexus.mitre.cache import MitreCache
from nexus.mitre.models import MitreIndex
from nexus.mitre.parser import MitreDataError, parse_snapshot, parse_stix

log = logging.getLogger(__name__)

BUNDLED_SNAPSHOT = "enterprise-attack.json"
USER_AGENT = "NEXUS/0.1 (authorized security assessment tool)"


class MitreClient:
    """Loads techniques offline first; network refresh is explicit and optional."""

    def __init__(
        self,
        cache: MitreCache | None = None,
        allow_network: bool = True,
        dataset_url: str = MITRE_DATASET_URL,
    ) -> None:
        self.cache = cache
        self.allow_network = allow_network
        self.dataset_url = dataset_url
        self._index: MitreIndex | None = None
        self._source = "bundled"

    # -- loading ---------------------------------------------------------
    def load(self, prefer_cache: bool = True) -> MitreIndex:
        if self._index is not None:
            return self._index
        if prefer_cache and self.cache is not None:
            cached = self.cache.load()
            if cached is not None:
                self._index = cached
                self._source = "cache"
                return cached
        self._index = self._load_bundled()
        self._source = "bundled"
        return self._index

    def _load_bundled(self) -> MitreIndex:
        path = Path(str(resources.files("nexus.mitre").joinpath("data", BUNDLED_SNAPSHOT)))
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return parse_snapshot(payload)
        except (OSError, json.JSONDecodeError, MitreDataError) as exc:
            log.error("bundled ATT&CK snapshot unavailable: %s", exc)
            return MitreIndex(techniques=[], count=0)

    @property
    def index(self) -> MitreIndex:
        return self.load()

    @property
    def source(self) -> str:
        return self._source

    @property
    def technique_ids(self) -> set[str]:
        return self.index.ids()

    def status_text(self) -> str:
        index = self.load()
        origin = {"bundled": "bundled snapshot", "cache": "cached download", "download": "downloaded"}.get(
            self._source, self._source
        )
        generated = f" · {index.generated}" if index.generated else ""
        return f"{len(index.techniques)} techniques · {origin}{generated}"

    def clear_cache(self) -> None:
        if self.cache is not None:
            self.cache.clear()

    def refresh(self, timeout: float = 60.0) -> tuple[bool, str]:
        """Download the official STIX bundle. Returns (ok, message)."""
        if not self.allow_network:
            return False, "Network access is disabled in Settings."
        if self.cache is None:
            return False, "No cache directory is configured."
        try:
            request = urllib.request.Request(self.dataset_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
                raw = response.read()
            bundle = json.loads(raw.decode("utf-8"))
            index = parse_stix(bundle)
        except (OSError, ValueError, json.JSONDecodeError, MitreDataError) as exc:
            log.warning("ATT&CK refresh failed: %s", exc)
            return False, f"Refresh failed: {exc}"
        self.cache.save(index)
        self._index = index
        self._source = "download"
        return True, f"Updated ATT&CK snapshot: {len(index.techniques)} techniques."
