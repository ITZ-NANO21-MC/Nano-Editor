"""T-125: el backend/modelo por función se respeta al cambiarlo en la UI."""
import json
from types import SimpleNamespace

import pytest

from config import config
from event_bus import Events, event_bus


@pytest.fixture
def fake_config(monkeypatch):
    values = {
        "AI_BACKEND": "litellm",
        "AI_MODEL": "gemini/gemini-2.0-flash",
        "OPENCODE_MODEL": "opencode/big-pickle",
        "AUTOCOMPLETE_BACKEND": "opencode-cli",
        "SNIPPET_BACKEND": "litellm",
        "AI_TIMEOUT": "60",
    }
    monkeypatch.setattr(config, "get", lambda key, default=None: values.get(key, default))
    monkeypatch.setattr(
        config, "get_int", lambda key, default=0: int(values.get(key, default))
    )
    return values


def test_backend_for_autocomplete_resolves_opencode_model(fake_config):
    from ai.client import AIClient

    client = AIClient().backend_for("autocomplete")
    assert client.backend.name == "opencode-cli"
    assert client.role == "autocomplete"
    assert client.resolve_model() == "opencode/big-pickle"


def test_snippet_role_keeps_litellm_model(fake_config):
    from ai.client import AIClient

    client = AIClient().backend_for("snippet")
    assert client.backend.name == "litellm"
    assert client.resolve_model() == "gemini/gemini-2.0-flash"


def test_role_model_override_wins(fake_config):
    from ai.client import AIClient

    fake_config["AUTOCOMPLETE_MODEL"] = "opencode/hy4-flash-free"
    client = AIClient().backend_for("autocomplete")
    assert client.resolve_model() == "opencode/hy4-flash-free"


def test_assistant_uses_injected_client_model():
    from ai.assistant import AIAssistant

    class _Client:
        def resolve_model(self):
            return "opencode/big-pickle"

    assert AIAssistant(client=_Client())._get_model() == "opencode/big-pickle"


def test_snippet_generator_uses_injected_client_model():
    from ai.snippet_generator import generate_snippet

    class _Client:
        def __init__(self):
            self.model = None

        def resolve_model(self):
            return "opencode/big-pickle"

        def chat_completion(self, messages, model):
            self.model = model
            payload = {"prefix": "p", "body": "x = 1", "description": "d"}
            message = SimpleNamespace(content=json.dumps(payload))
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    client = _Client()
    generate_snippet("desc", "python", client=client)
    assert client.model == "opencode/big-pickle"


def test_changing_role_backend_emits_event(fake_config):
    from ui.sidebar import AIModelSettingsWindow

    seen = []
    listener = lambda name: seen.append(name)
    event_bus.subscribe(Events.AI_BACKEND_CHANGED, listener)
    saved = []
    panel = SimpleNamespace(
        config=SimpleNamespace(set=lambda k, v: saved.append((k, v)), save=lambda: True),
        model_status=SimpleNamespace(configure=lambda **kw: None),
    )
    try:
        AIModelSettingsWindow._set_role_backend(panel, "AUTOCOMPLETE_BACKEND", "opencode-cli")
        assert saved == [("AUTOCOMPLETE_BACKEND", "opencode-cli")]
        assert seen == ["AUTOCOMPLETE_BACKEND"]
    finally:
        event_bus.unsubscribe(Events.AI_BACKEND_CHANGED, listener)


def test_global_backend_change_keeps_role_override(fake_config):
    from ai.client import AIClient

    client = AIClient().backend_for("autocomplete")
    fake_config["AI_BACKEND"] = "litellm"
    event_bus.emit(Events.AI_BACKEND_CHANGED, "litellm")

    assert client.backend.name == "opencode-cli"
    assert client.resolve_model() == "opencode/big-pickle"


def test_snippet_generator_fallback_without_resolver():
    from config import config
    from ai.snippet_generator import generate_snippet

    class _Client:
        def __init__(self):
            self.model = None

        def chat_completion(self, messages, model):
            self.model = model
            payload = {"prefix": "p", "body": "x = 1", "description": "d"}
            message = SimpleNamespace(content=json.dumps(payload))
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    import ai.snippet_generator as module

    original = config.get
    config.get = lambda key, default=None: (
        "gemini/gemini-2.0-flash" if key == "AI_MODEL" else default
    )
    try:
        client = _Client()
        generate_snippet("desc", "python", client=client)
        assert client.model == "gemini/gemini-2.0-flash"
        assert module.config is config
    finally:
        config.get = original
