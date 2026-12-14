"""Application settings and XDG-compliant filesystem locations.

Settings live in a TOML file. Nothing in this module touches the network and
no user-specific absolute paths are hardcoded: locations are derived from the
XDG base directory variables, with the standard fallbacks.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path

MITRE_DATASET_URL = (
    "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/"
    "enterprise-attack/enterprise-attack.json"
)

DEFAULT_CONFIG_TEXT = """# NEXUS configuration
theme = "dark"

# Recommendation engine
max_recommendations_per_node = 5
# 0.30 hides weak matches; lower it to see more candidates
min_recommendation_score = 0.30
# auto | token | sentence-transformers
semantic_backend = "auto"
# path to a trained ranking model, empty for none
ranking_model = ""

# MITRE ATT&CK
allow_network = true
mitre_cache_ttl_days = 14
mitre_dataset_url = "%s"

# Project handling
autosave_interval_minutes = 5
""" % MITRE_DATASET_URL


@dataclass(frozen=True)
class Paths:
    """Resolved application paths."""

    config_dir: Path
    config_file: Path
    data_dir: Path
    cache_dir: Path
    database_file: Path
    models_dir: Path
    log_file: Path

    def ensure(self) -> "Paths":
        """Create every directory the application expects to exist."""
        for directory in (self.config_dir, self.data_dir, self.cache_dir, self.models_dir):
            directory.mkdir(parents=True, exist_ok=True)
        return self


def _xdg(env_var: str, fallback: str) -> Path:
    value = os.environ.get(env_var, "").strip()
    return Path(value).expanduser() if value else Path.home() / fallback


def default_paths() -> Paths:
    """Return XDG-based paths for NEXUS state."""
    config_dir = _xdg("XDG_CONFIG_HOME", ".config") / "nexus"
    data_dir = _xdg("XDG_DATA_HOME", ".local/share") / "nexus"
    cache_dir = _xdg("XDG_CACHE_HOME", ".cache") / "nexus"
    return Paths(
        config_dir=config_dir,
        config_file=config_dir / "config.toml",
        data_dir=data_dir,
        cache_dir=cache_dir,
        database_file=data_dir / "nexus.sqlite3",
        models_dir=data_dir / "models",
        log_file=data_dir / "nexus.log",
    )


@dataclass
class Settings:
    """Validated application settings."""

    theme: str = "dark"
    max_recommendations_per_node: int = 5
    min_recommendation_score: float = 0.30
    semantic_backend: str = "auto"
    ranking_model: str = ""
    allow_network: bool = True
    mitre_cache_ttl_days: int = 14
    mitre_dataset_url: str = MITRE_DATASET_URL
    autosave_interval_minutes: int = 5
    paths: Paths = field(default_factory=default_paths)

    def __post_init__(self) -> None:
        self.max_recommendations_per_node = max(1, min(25, int(self.max_recommendations_per_node)))
        self.min_recommendation_score = min(0.95, max(0.0, float(self.min_recommendation_score)))
        self.mitre_cache_ttl_days = max(0, int(self.mitre_cache_ttl_days))
        self.autosave_interval_minutes = max(0, int(self.autosave_interval_minutes))
        if self.semantic_backend not in {"auto", "token", "sentence-transformers"}:
            self.semantic_backend = "auto"

    @property
    def ranking_model_path(self) -> Path | None:
        raw = (self.ranking_model or "").strip()
        if not raw:
            return None
        return Path(raw).expanduser()

    def with_paths(self, paths: Paths) -> "Settings":
        return replace(self, paths=paths)


def load_settings(paths: Paths | None = None) -> Settings:
    """Load settings from disk, creating a documented default file once."""
    paths = (paths or default_paths()).ensure()
    if not paths.config_file.exists():
        try:
            paths.config_file.write_text(DEFAULT_CONFIG_TEXT, encoding="utf-8")
        except OSError:
            # A read-only configuration directory must not stop the application.
            pass
    data: dict[str, object] = {}
    if paths.config_file.exists():
        try:
            with paths.config_file.open("rb") as handle:
                loaded = tomllib.load(handle)
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, tomllib.TOMLDecodeError):
            data = {}
    known = {
        key: value
        for key, value in data.items()
        if key in Settings.__dataclass_fields__ and key != "paths"
    }
    try:
        return Settings(paths=paths, **known)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return Settings(paths=paths)


def _toml_string(value: str) -> str:
    """Escape a value for a TOML basic string (JSON escaping is compatible)."""
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def save_settings(settings: Settings) -> None:
    """Persist settings as TOML (a small, explicit writer)."""
    lines = [
        "# NEXUS configuration",
        f"theme = {_toml_string(settings.theme)}",
        f"max_recommendations_per_node = {settings.max_recommendations_per_node}",
        f"min_recommendation_score = {settings.min_recommendation_score}",
        f"semantic_backend = {_toml_string(settings.semantic_backend)}",
        f"ranking_model = {_toml_string(settings.ranking_model)}",
        f"allow_network = {'true' if settings.allow_network else 'false'}",
        f"mitre_cache_ttl_days = {settings.mitre_cache_ttl_days}",
        f"mitre_dataset_url = {_toml_string(settings.mitre_dataset_url)}",
        f"autosave_interval_minutes = {settings.autosave_interval_minutes}",
        "",
    ]
    settings.paths.ensure()
    settings.paths.config_file.write_text("\n".join(lines), encoding="utf-8")
