"""Dataset construction for the optional ranking model.

The seed examples are analyst-labelled tool preferences for described
assessment stages. They are training data, not evidence of tool effectiveness.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from nexus.catalog.models import ToolCatalog
from nexus.core.models import GraphNode, NodeCategory
from nexus.recommender.features import DEFAULT_WEIGHTS, FeatureExtractor


@dataclass(frozen=True)
class TrainingExample:
    index: int
    node: GraphNode
    preferred_tools: tuple[str, ...]


def seed_examples_path() -> Path:
    return Path(str(resources.files("nexus.ml").joinpath("data", "training_examples.json")))


def load_seed_examples(path: Path | None = None) -> list[TrainingExample]:
    payload = json.loads(Path(path or seed_examples_path()).read_text(encoding="utf-8"))
    examples: list[TrainingExample] = []
    for index, raw in enumerate(payload.get("examples", [])):
        try:
            category = NodeCategory(raw.get("category", "custom"))
        except ValueError:
            category = NodeCategory.CUSTOM
        node = GraphNode(
            id=f"example-{index}",
            name=str(raw.get("name", "")),
            description=str(raw.get("description", "")),
            objectives=str(raw.get("objectives", "")),
            category=category,
            operating_system=str(raw.get("operating_system", "any")),
            environment=str(raw.get("environment", "")),
            techniques=[str(item) for item in raw.get("techniques", [])],
        )
        examples.append(
            TrainingExample(
                index=index,
                node=node,
                preferred_tools=tuple(str(item) for item in raw.get("preferred_tools", [])),
            )
        )
    if not examples:
        raise ValueError("training dataset is empty")
    return examples


def build_training_rows(
    catalog: ToolCatalog,
    examples: list[TrainingExample],
    weights: dict[str, float] | None = None,
) -> tuple[list[list[float]], list[int], list[int], list[str], list[float]]:
    """Return X, y, group ids, feature names and baseline scores."""
    extractor = FeatureExtractor(catalog.tools)
    active = weights or DEFAULT_WEIGHTS
    names = list(DEFAULT_WEIGHTS)
    rows: list[list[float]] = []
    labels: list[int] = []
    groups: list[int] = []
    baselines: list[float] = []
    for example in examples:
        for tool in catalog.tools:
            features = extractor.extract(example.node, tool)
            rows.append([getattr(features, name) for name in names])
            labels.append(1 if tool.id in example.preferred_tools else 0)
            groups.append(example.index)
            baselines.append(
                sum(active[name] * getattr(features, name) for name in names)
                / max(1e-9, sum(active.values()))
            )
    return rows, labels, groups, names, baselines
