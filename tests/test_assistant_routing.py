"""Tests del enrutamiento del cliente de asistencia."""
import ai.backend as backend_module
import ai.client as client_module


def _patch_config(monkeypatch, backend_name):
    values = {
        "AI_BACKEND": backend_name,
        "OPENCODE_MODEL": "opencode/hy4-flash-free",
        "AI_TIMEOUT": "60",
    }
    fake_get = lambda key, default=None: values.get(key, default)
    monkeypatch.setattr(client_module.config, "get", fake_get)
    monkeypatch.setattr(backend_module.config, "get", fake_get)
    monkeypatch.setattr(client_module.config, "get_int", lambda key, default=0: int(fake_get(key, default)))


def test_for_assistance_uses_cli_backend_with_opencode(monkeypatch):
    _patch_config(monkeypatch, "opencode")
    client = client_module.AIClient()
    assistance = client.for_assistance()
    assert assistance is not client
    assert assistance.backend.name == "opencode-cli"
    assert assistance.backend.default_model == "opencode/hy4-flash-free"


def test_for_assistance_uses_litellm_with_litellm(monkeypatch):
    _patch_config(monkeypatch, "litellm")
    client = client_module.AIClient()
    assert client.for_assistance().backend.name == "litellm"


def test_assistant_and_completion_accept_injected_client():
    from ai.assistant import AIAssistant
    from ai.completion import AICompletionEngine

    sentinel = object()
    assert AIAssistant(client=sentinel).ai_client is sentinel
    assert AICompletionEngine(assistant=sentinel).ai is sentinel
