"""Tests del backend por función."""
import ai.client as client_module


def _patch_config(monkeypatch, values):
    def fake_get(key, default=None):
        return values.get(key, default)

    monkeypatch.setattr(client_module.config, "get", fake_get)
    monkeypatch.setattr(client_module.config, "get_int", lambda key, default=0: int(fake_get(key, default)))


def test_role_backend_uses_specific_override(monkeypatch):
    _patch_config(monkeypatch, {"AI_BACKEND": "opencode", "AUTOCOMPLETE_BACKEND": "litellm"})
    client = client_module.AIClient()
    assert client.backend_for("autocomplete").backend.name == "litellm"
    assert client.backend_for("agent").backend.name == "opencode"


def test_role_backend_falls_back_to_global(monkeypatch):
    _patch_config(monkeypatch, {"AI_BACKEND": "opencode-cli"})
    client = client_module.AIClient()
    assert client.backend_for("snippet").backend.name == "opencode-cli"
