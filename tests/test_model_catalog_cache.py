"""Tests de la caché JSON del catálogo de LiteLLM."""
import json
import time


def test_save_and_load_cached_models(tmp_path):
    import ai.model_catalog as catalog

    catalog.save_cached_models(
        {"Gemini": ["gemini/gemini-2.0-flash"], "OpenAI": ["openai/gpt-4o"]},
        str(tmp_path),
    )
    data = catalog.load_cached_models(str(tmp_path))
    assert data["Gemini"] == ["gemini/gemini-2.0-flash"]
    assert data["OpenAI"] == ["openai/gpt-4o"]


def test_invalid_cache_returns_empty(tmp_path):
    import ai.model_catalog as catalog

    target = tmp_path / ".nano" / "model_catalog.json"
    target.parent.mkdir(parents=True)
    target.write_text("{ invalid", encoding="utf-8")
    assert catalog.load_cached_models(str(tmp_path)) == {}


def test_expired_cache_returns_empty(tmp_path):
    import ai.model_catalog as catalog

    catalog.save_cached_models({"Gemini": ["gemini/x"]}, str(tmp_path))
    assert catalog.load_cached_models(str(tmp_path), max_age=0) == {}
