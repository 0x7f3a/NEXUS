"""Shared fixtures. The suite never touches the network or the user's home."""

from __future__ import annotations

import pytest

from nexus.catalog.loader import load_catalog
from nexus.config.settings import Paths, Settings
from nexus.core.models import GraphEdge, GraphNode, NodeCategory, Project
from nexus.mitre.client import MitreClient


@pytest.fixture
def paths(tmp_path) -> Paths:
    base = tmp_path / "state"
    return Paths(
        config_dir=base / "config",
        config_file=base / "config" / "config.toml",
        data_dir=base / "data",
        cache_dir=base / "cache",
        database_file=base / "data" / "nexus.sqlite3",
        models_dir=base / "data" / "models",
        log_file=base / "data" / "nexus.log",
    ).ensure()


@pytest.fixture
def settings(paths: Paths) -> Settings:
    return Settings(paths=paths)


@pytest.fixture(scope="session")
def catalog():
    return load_catalog()


@pytest.fixture(scope="session")
def mitre():
    return MitreClient().load()


@pytest.fixture
def project() -> Project:
    project = Project(name="Test assessment", description="Authorised lab test.")
    discovery = project.add_node(
        GraphNode(
            name="Content discovery",
            category=NodeCategory.ENUMERATION,
            description="Enumerate web paths on the staging application.",
            objectives="Find hidden directories with an approved wordlist.",
            operating_system="linux",
            environment="web application",
            techniques=["T1595"],
            status="defined",
        )
    )
    tls = project.add_node(
        GraphNode(
            name="TLS review",
            category=NodeCategory.VULNERABILITY_ASSESSMENT,
            description="Check protocols and ciphers.",
            objectives="Confirm TLS configuration meets the baseline.",
            operating_system="linux",
            environment="external perimeter",
        )
    )
    project.add_edge(GraphEdge(source=discovery.id, target=tls.id))
    return project
