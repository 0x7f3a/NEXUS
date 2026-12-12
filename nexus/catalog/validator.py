"""Structural validation for catalog payloads before model construction."""

from __future__ import annotations

from typing import Any


class CatalogError(ValueError):
    """Raised when catalog data is missing or malformed."""


REQUIRED_TOOL_FIELDS = (
    "id",
    "name",
    "category",
    "description",
    "capabilities",
    "platforms",
    "node_categories",
    "documentation_url",
)


def validate_catalog_payload(payload: Any) -> None:
    if not isinstance(payload, dict):
        raise CatalogError("catalog root must be an object")
    tools = payload.get("tools")
    if not isinstance(tools, list) or not tools:
        raise CatalogError("catalog must contain a non-empty 'tools' list")
    seen: set[str] = set()
    for index, tool in enumerate(tools):
        if not isinstance(tool, dict):
            raise CatalogError(f"tool #{index} must be an object")
        for field in REQUIRED_TOOL_FIELDS:
            if field not in tool:
                raise CatalogError(f"tool #{index} is missing '{field}'")
        tool_id = tool["id"]
        if tool_id in seen:
            raise CatalogError(f"duplicate tool id '{tool_id}'")
        seen.add(tool_id)
        if not isinstance(tool["capabilities"], list) or not tool["capabilities"]:
            raise CatalogError(f"tool '{tool_id}' must list capabilities")
        if not isinstance(tool["platforms"], list) or not tool["platforms"]:
            raise CatalogError(f"tool '{tool_id}' must list platforms")
