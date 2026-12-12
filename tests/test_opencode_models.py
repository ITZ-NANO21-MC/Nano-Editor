"""Tests del catálogo de modelos de OpenCode."""
import io
import json
from types import SimpleNamespace


def _console_payload(ids):
    return io.BytesIO(
        json.dumps({"object": "list", "data": [{"id": i, "owned_by": "opencode"} for i in ids]}).encode()
    )


def _patch_cli(monkeypatch, module, stdout):
    monkeypatch.setattr(
        module.subprocess, "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout=stdout),
    )


def test_list_models_parses_provider_prefixes(monkeypatch):
    import ai.opencode_models as m

    m.clear_cache()
    _patch_cli(monkeypatch, m, "google/gemini-2.5-flash\nopenai/gpt-4o\n")
    monkeypatch.setattr(m.urllib_request, "urlopen", lambda *a, **k: _console_payload([]))
    models = m.list_models()
    assert models["google"] == ["gemini-2.5-flash"]
    assert models["openai"] == ["gpt-4o"]


def test_list_models_returns_empty_on_failure(monkeypatch):
    import ai.opencode_models as m

    m.clear_cache()

    def boom(*a, **k):
        raise FileNotFoundError()

    monkeypatch.setattr(m.subprocess, "run", boom)
    monkeypatch.setattr(m.urllib_request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError()))
    assert m.list_models() == {}


def test_list_models_merges_console_catalog(monkeypatch):
    import ai.opencode_models as m

    m.clear_cache()
    _patch_cli(monkeypatch, m, "opencode/hy4-flash-free\ngoogle/gemini-2.5-flash\n")
    monkeypatch.setattr(
        m.urllib_request, "urlopen",
        lambda *a, **k: _console_payload(["hy4-flash-free", "claude-sonnet-5-5"]),
    )
    models = m.list_models()
    assert "google" in models and "opencode" in models
    assert "hy4-flash-free" in models["opencode"]
    assert models["opencode"].count("hy4-flash-free") == 1
    assert "claude-sonnet-5-5" in models["opencode"]
