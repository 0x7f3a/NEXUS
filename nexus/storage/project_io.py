"""Portable JSON project interchange with strict validation."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from nexus.core.models import SCHEMA_VERSION, Project

MAX_IMPORT_BYTES = 8 * 1024 * 1024


class ProjectFormatError(ValueError):
    """Raised when an imported project file is unsafe or malformed."""


def project_to_json(project: Project) -> str:
    return json.dumps(project.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"


def project_from_json(text: str) -> Project:
    try:
        payload: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProjectFormatError(f"not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ProjectFormatError("project root must be a JSON object")
    version = payload.get("schema_version", 0)
    if not isinstance(version, int) or isinstance(version, bool):
        raise ProjectFormatError(f"project schema version {version!r} is not a number")
    if version > SCHEMA_VERSION:
        raise ProjectFormatError(
            f"project schema version {version} is newer than this NEXUS build supports"
        )
    for forbidden in ("__reduce__", "__class__", "eval", "exec"):
        if forbidden in payload:
            raise ProjectFormatError(f"project contains a forbidden key: {forbidden}")
    try:
        return Project.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0] if exc.errors() else {}
        location = ".".join(str(part) for part in first.get("loc", ()))
        message = first.get("msg", "invalid project data")
        raise ProjectFormatError(f"invalid project ({location or 'root'}): {message}") from exc


def load_project_file(path: Path) -> Project:
    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise ProjectFormatError(f"cannot read {path.name}: {exc}") from exc
    if size > MAX_IMPORT_BYTES:
        raise ProjectFormatError("project file is too large (limit 8 MB)")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ProjectFormatError(f"cannot read {path.name}: {exc}") from exc
    return project_from_json(text)


def save_project_file(project: Project, path: Path) -> None:
    """Write atomically so an interrupted save cannot corrupt the previous file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = project_to_json(project)
    handle = tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    )
    try:
        with handle:
            handle.write(text)
        os.replace(handle.name, path)
    except OSError:
        try:
            os.unlink(handle.name)
        except OSError:
            pass
        raise
