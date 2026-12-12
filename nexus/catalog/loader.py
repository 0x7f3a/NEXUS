"""Load the curated tool catalog from package data or a user file."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path

from nexus.catalog.models import ToolCatalog
from nexus.catalog.validator import CatalogError, validate_catalog_payload

DATA_FILE = "tools.json"


def bundled_catalog_path() -> Path:
    return Path(str(resources.files("nexus.catalog").joinpath("data", DATA_FILE)))


def load_catalog(path: Path | None = None) -> ToolCatalog:
    """Load and validate the catalog. Raises :class:`CatalogError` on bad data."""
    source = path or bundled_catalog_path()
    try:
        payload = json.loads(Path(source).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CatalogError(f"catalog file not found: {source}") from exc
    except json.JSONDecodeError as exc:
        raise CatalogError(f"catalog is not valid JSON: {exc}") from exc
    validate_catalog_payload(payload)
    try:
        return ToolCatalog.model_validate(payload)
    except Exception as exc:  # pydantic validation error
        raise CatalogError(f"catalog metadata is invalid: {exc}") from exc
