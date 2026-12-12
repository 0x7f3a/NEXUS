"""MITRE ATT&CK technique models."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nexus.core.models import TECHNIQUE_ID_PATTERN

TACTIC_LABELS = {
    "reconnaissance": "Reconnaissance",
    "resource-development": "Resource Development",
    "initial-access": "Initial Access",
    "execution": "Execution",
    "persistence": "Persistence",
    "privilege-escalation": "Privilege Escalation",
    "defense-evasion": "Defense Evasion",
    "credential-access": "Credential Access",
    "discovery": "Discovery",
    "lateral-movement": "Lateral Movement",
    "collection": "Collection",
    "command-and-control": "Command and Control",
    "exfiltration": "Exfiltration",
    "impact": "Impact",
}


class Technique(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    tactics: list[str] = Field(default_factory=list)
    description: str = ""
    url: str = ""
    deprecated: bool = False

    @field_validator("id")
    @classmethod
    def _valid_id(cls, value: str) -> str:
        technique = value.strip().upper()
        if not TECHNIQUE_ID_PATTERN.match(technique):
            raise ValueError(f"invalid ATT&CK identifier: {value}")
        return technique

    @property
    def tactic_labels(self) -> list[str]:
        return [TACTIC_LABELS.get(tactic, tactic.replace("-", " ").title()) for tactic in self.tactics]

    @property
    def is_subtechnique(self) -> bool:
        return "." in self.id


class MitreIndex(BaseModel):
    source: str = "MITRE ATT&CK"
    source_url: str = "https://attack.mitre.org/"
    generated: str = ""
    count: int = 0
    techniques: list[Technique] = Field(default_factory=list)

    def _by_id(self) -> dict[str, Technique]:
        return {technique.id: technique for technique in self.techniques}

    def get(self, technique_id: str) -> Technique | None:
        return self._by_id().get(technique_id.strip().upper())

    def contains(self, technique_id: str) -> bool:
        return self.get(technique_id) is not None

    def ids(self) -> set[str]:
        return set(self._by_id())

    def tactics(self) -> list[str]:
        return sorted({tactic for technique in self.techniques for tactic in technique.tactics})

    def search(self, text: str = "", tactic: str = "") -> list[Technique]:
        query = text.strip().lower()
        results = []
        for technique in self.techniques:
            if tactic and tactic not in technique.tactics:
                continue
            if query:
                haystack = f"{technique.id} {technique.name} {technique.description}".lower()
                if query not in haystack:
                    continue
            results.append(technique)
        return sorted(results, key=lambda item: item.id)
