"""Tests del catálogo de modelos de OpenCode."""
from types import SimpleNamespace


def test_list_models_parses_provider_prefixes(monkeypatch):
    import ai.opencode_models as m

    m.clear_cache()
    monkeypatch.setattr(
        m.subprocess, "run",
        lambda *a, **k: SimpleNamespace(
            returncode=0,
            stdout="google/gemini-2.5-flash\nopenai/gpt-4o\n",
        ),
    )
    models = m.list_models()
    assert models["google"] == ["gemini-2.5-flash"]
    assert models["openai"] == ["gpt-4o"]


def test_list_models_returns_empty_on_failure(monkeypatch):
    import ai.opencode_models as m

    m.clear_cache()

    def boom(*a, **k):
        raise FileNotFoundError()

    monkeypatch.setattr(m.subprocess, "run", boom)
    assert m.list_models() == {}
