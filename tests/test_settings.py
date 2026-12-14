"""Configuration loading, saving and clamping."""

from __future__ import annotations

from nexus.config.settings import Settings, load_settings, save_settings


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
