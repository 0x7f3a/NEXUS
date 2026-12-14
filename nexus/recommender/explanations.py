"""Human-readable, evidence-based explanations for recommendations."""

from __future__ import annotations

from nexus.catalog.models import Tool
from nexus.core.models import GraphNode, NodeCategory
from nexus.recommender.features import FeatureVector, matched_capabilities


def build_reasons(
    node: GraphNode,
    tool: Tool,
    features: FeatureVector,
    matched_techniques: list[str],
    neighbour_categories: set[NodeCategory],
    host_platform: str = "",
) -> list[str]:
    """Return short statements, each traceable to a real feature."""
    reasons: list[str] = []
    if features.category_match:
        reasons.append(
            f"Category '{node.category.label}' is inside the tool's documented scope."
        )
    else:
        reasons.append(
            f"Category '{node.category.label}' is outside the tool's stated node categories; "
            "the match comes from text and technique overlap."
        )

    capabilities = matched_capabilities(node, tool)
    if capabilities:
        reasons.append("Documented capabilities overlap the objectives: " + "; ".join(capabilities[:3]) + ".")

    if matched_techniques:
        reasons.append("The tool's documented ATT&CK coverage includes " + ", ".join(matched_techniques) + ".")

    if features.platform_match:
        reasons.append(
            f"The tool is listed for this machine's platform ({host_platform or 'any'})."
        )
    else:
        reasons.append(
            f"The tool is not listed for this machine's platform ({host_platform or 'any'}). "
            "Check the prerequisite notes before using it."
        )

    if features.environment_match >= 0.5 and node.environment.strip():
        reasons.append(f"Environment '{node.environment.strip()}' fits the tool's described use.")

    if features.neighbour_affinity > 0:
        shared = sorted({category.label for category in neighbour_categories if category in tool.node_categories})
        if shared:
            reasons.append("Connected stages also fall under: " + ", ".join(shared[:3]) + ".")

    if features.context_depth == 0:
        reasons.append("This stage has no description or objectives, so the match rests on category alone.")

    return reasons


def build_alternatives(
    tool: Tool,
    candidates: list[tuple[Tool, float]],
    limit: int = 2,
) -> list[dict[str, object]]:
    alternatives = [
        {"id": other.id, "name": other.name, "category": other.category, "score": round(score, 3)}
        for other, score in candidates
        if other.id != tool.id
    ]
    return alternatives[:limit]
