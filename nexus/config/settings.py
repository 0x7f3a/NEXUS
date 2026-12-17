"""Application settings and XDG-compliant filesystem locations.

Settings live in a TOML file. Nothing in this module touches the network and
no user-specific absolute paths are hardcoded: locations are derived from the
XDG base directory variables, with the standard fallbacks.
"""

from __future__ import annotations

import logging
import os
import tomllib
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

from nexus.storage.atomic import atomic_write_text

log = logging.getLogger(__name__)

CONFIG_VERSION = 2
LEGACY_MIN_RECOMMENDATION_SCORE = 0.15
MITRE_DATASET_URL = (
    "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/"
    "enterprise-attack/enterprise-attack.json"
)

DEFAULT_CONFIG_TEXT = f"""# NEXUS configuration
config_version = {CONFIG_VERSION}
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
    # Set by load_settings() when an old file was upgraded. Not a config key.
    migration_notice: str = field(default="", init=False, repr=False, compare=False)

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
    """Load settings from disk, creating a documented default file once.

    Configuration files from older NEXUS builds are upgraded in place. The old
    default minimum score (0.15) becomes 0.30 one time; after that, any value
    the user saves is kept as written.
    """
    paths = (paths or default_paths()).ensure()
    created = False
    if not paths.config_file.exists():
        created = True
        try:
            atomic_write_text(paths.config_file, DEFAULT_CONFIG_TEXT)
        except OSError:
            # A read-only configuration directory must not stop the application.
            pass
    data: dict[str, object] = {}
    parsed = False
    if not created and paths.config_file.exists():
        try:
            with paths.config_file.open("rb") as handle:
                loaded = tomllib.load(handle)
            if isinstance(loaded, dict):
                data = loaded
                parsed = True
        except (OSError, tomllib.TOMLDecodeError):
            # Keep a damaged file untouched; run with defaults for this session.
            data = {}
    known_keys = {
        item.name for item in fields(Settings) if item.init and item.name != "paths"
    }
    known = {key: value for key, value in data.items() if key in known_keys}

    notice = ""
    needs_upgrade = False
    if parsed:
        version = data.get("config_version", 1)
        if isinstance(version, bool) or not isinstance(version, int):
            version = 1
        if version < CONFIG_VERSION:
            needs_upgrade = True
            score = known.get("min_recommendation_score")
            if (
                isinstance(score, (int, float))
                and not isinstance(score, bool)
                and abs(float(score) - LEGACY_MIN_RECOMMENDATION_SCORE) < 1e-9
            ):
                known["min_recommendation_score"] = Settings.min_recommendation_score
                notice = (
                    "Settings file upgraded: the old minimum score 0.15 is now 0.30. "
                    "Change Minimum score in Settings if you need a lower value."
                )
    try:
        settings = Settings(paths=paths, **known)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        # Keep a file with an invalid value untouched; use defaults for this session.
        settings = Settings(paths=paths)
        needs_upgrade = False
        notice = (
            "The settings file has an invalid value. NEXUS uses defaults for this "
            "session and leaves the file unchanged."
        )
    if needs_upgrade:
        try:
            save_settings(settings)
        except OSError:
            log.warning("could not write the upgraded settings file", exc_info=True)
    settings.migration_notice = notice
    return settings

def _toml_string(value: str) -> str:
    """Escape a value for a TOML basic string (JSON escaping is compatible)."""
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def save_settings(settings: Settings) -> None:
    """Persist settings as TOML (a small, explicit writer)."""
    lines = [
        "# NEXUS configuration",
        f"config_version = {CONFIG_VERSION}",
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
    atomic_write_text(settings.paths.config_file, "\n".join(lines))
