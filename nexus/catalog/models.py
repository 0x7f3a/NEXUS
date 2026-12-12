"""Validated tool-catalog metadata."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nexus.core.models import NodeCategory

ALLOWED_PLATFORMS = {"linux", "macos", "windows"}


class Tool(BaseModel):
    """One documented security tool. Metadata only: NEXUS never runs it."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9.-]*$")
    name: str = Field(min_length=1, max_length=80)
    category: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=600)
    capabilities: list[str] = Field(min_length=1)
    platforms: list[str] = Field(min_length=1)
    node_categories: list[NodeCategory] = Field(min_length=1)
    input_requirements: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    documentation_url: str = Field(min_length=8, max_length=300)
    mitre_techniques: list[str] = Field(default_factory=list)
    environments: list[str] = Field(default_factory=list)

    @field_validator("platforms")
    @classmethod
    def _known_platforms(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip().lower() for item in value if item.strip()]
        unknown = set(cleaned) - ALLOWED_PLATFORMS
        if unknown:
            raise ValueError(f"unknown platforms: {sorted(unknown)}")
        return sorted(set(cleaned))

    @field_validator("documentation_url")
    @classmethod
    def _https_only(cls, value: str) -> str:
        if not value.startswith("https://"):
            raise ValueError("documentation URL must use https")
        return value

    @field_validator("mitre_techniques")
    @classmethod
    def _upper(cls, value: list[str]) -> list[str]:
        return sorted({item.strip().upper() for item in value if item.strip()})

    @field_validator("capabilities", "input_requirements", "dependencies", "limitations")
    @classmethod
    def _strip(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value if item.strip()]
        if not cleaned:
            raise ValueError("list must not be empty")
        return cleaned

    def supports(self, operating_system: str) -> bool:
        os_name = (operating_system or "any").strip().lower()
        if os_name in {"any", "all", "cross-platform", "unknown", ""}:
            return True
        aliases = {"windows": "windows", "win": "windows", "linux": "linux", "macos": "macos", "mac": "macos", "darwin": "macos"}
        target = aliases.get(os_name, os_name)
        return target in self.platforms


class ToolCatalog(BaseModel):
    """The full curated catalog with fast lookup helpers."""

    schema_version: int = 1
    curated: str = ""
    note: str = ""
    tools: list[Tool] = Field(default_factory=list)

    def get(self, tool_id: str) -> Tool | None:
        return next((tool for tool in self.tools if tool.id == tool_id), None)

    def categories(self) -> list[str]:
        return sorted({tool.category for tool in self.tools})

    def search(self, text: str = "", category: str = "") -> list[Tool]:
        query = text.strip().lower()
        results = []
        for tool in self.tools:
            if category and tool.category != category:
                continue
            if query:
                haystack = " ".join(
                    [tool.name, tool.description, tool.category, *tool.capabilities, *tool.mitre_techniques]
                ).lower()
                if query not in haystack:
                    continue
            results.append(tool)
        return sorted(results, key=lambda tool: tool.name.lower())

    def for_category(self, node_category: NodeCategory) -> list[Tool]:
        return [tool for tool in self.tools if node_category in tool.node_categories]
