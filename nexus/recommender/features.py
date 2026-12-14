"""Feature extraction for the NEXUS recommendation engine.

All features are deterministic, inspectable numbers derived from the project
node and the curated tool metadata. No hidden service is involved.
"""

from __future__ import annotations

import math
import platform
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, fields

from nexus.catalog.models import Tool
from nexus.core.models import GraphNode, NodeCategory

TOKEN_PATTERN = re.compile(r"[a-z][a-z0-9+#.-]{1,}")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "in", "into",
    "is", "it", "its", "of", "on", "or", "that", "the", "their", "this", "to", "with",
    "using", "use", "used", "can", "may", "must", "should", "will", "we", "our", "host",
    "hosts", "target", "targets", "based", "which", "other", "than",
}
# Small semantic normalisation so "enumeration" matches "enumerate".
SUFFIXES = ("ations", "ation", "ings", "ing", "ies", "es", "ed", "s")


def normalise_token(token: str) -> str:
    for suffix in SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            stem = token[: -len(suffix)]
            if suffix in {"ing", "ings", "ed"} and len(stem) > 3 and stem[-1] == stem[-2]:
                stem = stem[:-1]
            if suffix == "ies":
                stem += "y"
            return stem
    return token


def tokenize(text: str) -> list[str]:
    tokens = [normalise_token(token) for token in TOKEN_PATTERN.findall((text or "").lower())]
    return [token for token in tokens if token not in STOPWORDS and len(token) > 1]


def token_set(text: str) -> set[str]:
    return set(tokenize(text))


def cosine(counter_a: Counter[str], counter_b: Counter[str], idf: dict[str, float] | None = None) -> float:
    """Weighted cosine similarity over token counts."""
    if not counter_a or not counter_b:
        return 0.0

    def weight(token: str) -> float:
        return idf.get(token, 1.0) if idf else 1.0

    shared = set(counter_a) & set(counter_b)
    numerator = sum(counter_a[token] * counter_b[token] * weight(token) ** 2 for token in shared)
    norm_a = math.sqrt(sum(count * count * weight(token) ** 2 for token, count in counter_a.items()))
    norm_b = math.sqrt(sum(count * count * weight(token) ** 2 for token, count in counter_b.items()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return numerator / (norm_a * norm_b)


@dataclass(frozen=True)
class FeatureVector:
    category_match: float
    platform_match: float
    environment_match: float
    technique_overlap: float
    objective_similarity: float
    capability_similarity: float
    neighbour_affinity: float
    context_depth: float

    @property
    def names(self) -> list[str]:
        return [field.name for field in fields(self)]

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


DEFAULT_WEIGHTS: dict[str, float] = {
    "category_match": 0.30,
    "platform_match": 0.12,
    "environment_match": 0.06,
    "technique_overlap": 0.14,
    "objective_similarity": 0.16,
    "capability_similarity": 0.14,
    "neighbour_affinity": 0.05,
    "context_depth": 0.03,
}


def current_host_platform() -> str:
    """Return the platform NEXUS runs on, in the catalog's spelling.

    `tool.platforms` lists the systems a tool runs on, not the systems it
targets. The stage OS stays a separate fact.
    """
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    return (platform.system() or "any").strip().lower()


class FeatureExtractor:
    """Builds comparable tool profiles and node feature vectors."""

    def __init__(self, tools: list[Tool], host_platform: str | None = None) -> None:
        self.host_platform = (host_platform or current_host_platform()).strip().lower()
        self.tool_tokens: dict[str, Counter[str]] = {}
        self.capability_tokens: dict[str, Counter[str]] = {}
        document_frequency: Counter[str] = Counter()
        for tool in tools:
            tokens = Counter(tokenize(f"{tool.name} {tool.category} {tool.description}"))
            capabilities = Counter(tokenize(" ".join(tool.capabilities)))
            self.tool_tokens[tool.id] = tokens
            self.capability_tokens[tool.id] = capabilities
            for token in set(tokens) | set(capabilities):
                document_frequency[token] += 1
        total = max(1, len(tools))
        self.idf = {token: math.log((1 + total) / (1 + count)) + 1.0 for token, count in document_frequency.items()}

    def node_text(self, node: GraphNode) -> str:
        return " ".join(
            part
            for part in (node.name, node.description, node.objectives, node.category.label, node.environment, node.notes)
            if part
        )

    def node_counter(self, node: GraphNode) -> Counter[str]:
        return Counter(tokenize(self.node_text(node)))

    def neighbour_categories(self, neighbour_nodes: list[GraphNode]) -> set[NodeCategory]:
        categories: set[NodeCategory] = set()
        for node in neighbour_nodes:
            categories.add(node.category)
        return categories

    def extract(
        self,
        node: GraphNode,
        tool: Tool,
        neighbour_categories: set[NodeCategory] | None = None,
    ) -> FeatureVector:
        node_counter = self.node_counter(node)
        capability_counter = self.capability_tokens.get(tool.id) or Counter(
            tokenize(" ".join(tool.capabilities))
        )

        category_match = 1.0 if node.category in tool.node_categories else 0.0
        platform_match = 1.0 if tool.supports(self.host_platform) else 0.0

        environment_tokens = token_set(node.environment)
        tool_environments = token_set(" ".join(tool.environments))
        if not environment_tokens:
            environment_match = 0.5
        elif not tool_environments:
            environment_match = 0.3
        else:
            environment_match = len(environment_tokens & tool_environments) / len(environment_tokens)

        technique_overlap = 0.0
        if node.techniques:
            matched = set(node.techniques) & set(tool.mitre_techniques)
            technique_overlap = len(matched) / len(node.techniques)

        objective_counter = Counter(tokenize(f"{node.objectives} {node.description}"))
        objective_similarity = cosine(objective_counter, capability_counter, self.idf)
        capability_similarity = cosine(node_counter, capability_counter, self.idf)

        neighbours = neighbour_categories or set()
        if neighbours and tool.node_categories:
            affinity = len(neighbours & set(tool.node_categories)) / len(neighbours)
        else:
            affinity = 0.0

        context_depth = 1.0 if (node.objectives.strip() and node.description.strip()) else (
            0.5 if (node.objectives.strip() or node.description.strip()) else 0.0
        )

        return FeatureVector(
            category_match=round(category_match, 4),
            platform_match=round(platform_match, 4),
            environment_match=round(environment_match, 4),
            technique_overlap=round(technique_overlap, 4),
            objective_similarity=round(objective_similarity, 4),
            capability_similarity=round(capability_similarity, 4),
            neighbour_affinity=round(affinity, 4),
            context_depth=round(context_depth, 4),
        )


def matched_capabilities(node: GraphNode, tool: Tool) -> list[str]:
    """Capabilities whose wording overlaps the node objectives/description."""
    node_terms = token_set(f"{node.description} {node.objectives} {node.name} {node.category.value}")
    matched: list[str] = []
    for capability in tool.capabilities:
        terms = token_set(capability)
        if terms and len(terms & node_terms) / max(1, len(terms)) >= 0.34:
            matched.append(capability)
    return matched
