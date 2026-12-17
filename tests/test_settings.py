"""Configuration loading, saving and clamping."""

from __future__ import annotations

import pytest

from nexus.config.settings import CONFIG_VERSION, Settings, load_settings, save_settings


def test_load_creates_default_config(paths):
    settings = load_settings(paths)
    assert paths.config_file.exists()
    assert settings.semantic_backend == "auto"
    assert settings.paths.database_file == paths.database_file


def test_save_and_reload(paths):
    settings = load_settings(paths)
    settings.max_recommendations_per_node = 8
    settings.min_recommendation_score = 0.4
    settings.semantic_backend = "token"
    settings.autosave_interval_minutes = 0
    save_settings(settings)
    reloaded = load_settings(paths)
    assert reloaded.max_recommendations_per_node == 8
    assert reloaded.min_recommendation_score == 0.4
    assert reloaded.semantic_backend == "token"
    assert reloaded.autosave_interval_minutes == 0


def test_values_are_clamped(paths):
    settings = Settings(
        paths=paths,
        max_recommendations_per_node=999,
        min_recommendation_score=3.5,
        semantic_backend="unknown",
        mitre_cache_ttl_days=-5,
    )
    assert settings.max_recommendations_per_node == 25
    assert settings.min_recommendation_score == 0.95
    assert settings.semantic_backend == "auto"
    assert settings.mitre_cache_ttl_days == 0


def test_ranking_model_path_empty(paths):
    settings = Settings(paths=paths)
    assert settings.ranking_model_path is None


def test_special_characters_survive_a_save(paths):
    settings = load_settings(paths)
    awkward = '/home/analyst/my "models"\\ranking.json'
    settings.ranking_model = awkward
    save_settings(settings)
    assert load_settings(paths).ranking_model == awkward


def test_old_default_score_is_migrated_once(paths):
    paths.config_file.write_text(
        "max_recommendations_per_node = 7\n"
        "min_recommendation_score = 0.15\n"
        'semantic_backend = "token"\n',
        encoding="utf-8",
    )
    settings = load_settings(paths)
    assert settings.min_recommendation_score == 0.30
    assert settings.max_recommendations_per_node == 7
    assert settings.semantic_backend == "token"
    assert "0.30" in settings.migration_notice
    saved = paths.config_file.read_text(encoding="utf-8")
    assert f"config_version = {CONFIG_VERSION}" in saved
    assert "min_recommendation_score = 0.3" in saved

    # After the upgrade a deliberate 0.15 choice stays as written.
    settings.min_recommendation_score = 0.15
    save_settings(settings)
    again = load_settings(paths)
    assert again.min_recommendation_score == 0.15
    assert again.migration_notice == ""


def test_custom_old_score_is_kept(paths):
    paths.config_file.write_text("min_recommendation_score = 0.2\n", encoding="utf-8")
    settings = load_settings(paths)
    assert settings.min_recommendation_score == 0.2
    assert settings.migration_notice == ""
    assert f"config_version = {CONFIG_VERSION}" in paths.config_file.read_text(encoding="utf-8")


def test_damaged_config_file_is_not_overwritten(paths):
    paths.config_file.write_text("min_recommendation_score = [broken\n", encoding="utf-8")
    before = paths.config_file.read_text(encoding="utf-8")
    settings = load_settings(paths)
    assert settings.min_recommendation_score == 0.30
    assert settings.migration_notice == ""
    assert paths.config_file.read_text(encoding="utf-8") == before


def test_invalid_value_in_old_config_is_not_overwritten(paths):
    original = (
        "max_recommendations_per_node = 7\n"
        'min_recommendation_score = "bad"\n'
        'theme = "custom"\n'
    )
    paths.config_file.write_text(original, encoding="utf-8")
    settings = load_settings(paths)
    assert settings.min_recommendation_score == 0.30
    assert settings.max_recommendations_per_node == 5
    assert "invalid value" in settings.migration_notice
    assert paths.config_file.read_text(encoding="utf-8") == original


def test_failed_settings_save_keeps_the_previous_file(paths, monkeypatch):
    settings = load_settings(paths)
    original = paths.config_file.read_text(encoding="utf-8")
    settings.max_recommendations_per_node = 9

    def fail_replace(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr("nexus.storage.atomic.os.replace", fail_replace)
    with pytest.raises(OSError):
        save_settings(settings)
    assert paths.config_file.read_text(encoding="utf-8") == original
    assert [p.name for p in paths.config_dir.iterdir() if p.name.startswith(".config.toml.")] == []
