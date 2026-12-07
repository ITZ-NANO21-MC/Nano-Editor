"""Tests del selector de backend y su fallback (T-051)."""
import os
from types import SimpleNamespace

import pytest
import customtkinter as ctk
import tkinter as tk

from ai.backend import Backend, available_backends, register_backend, reset_backends, unregister_backend
from ai.client import AIClient
from config import config
from event_bus import Events, event_bus


class EchoBackend(Backend):
    name = "echo"

    def generate_content(self, prompt, model, tools=None, callback=None):
        return "echo"

    def chat_completion(self, messages, model, tools=None, stream=False):
        return "echo"

    def stream_chat_completion(self, messages, model, tools=None, on_delta=None):
        return "echo"

    def stream_content(self, prompt, model):
        yield "echo"


class BrokenBackend(EchoBackend):
    name = "broken"

    def chat_completion(self, messages, model, tools=None, stream=False):
        raise RuntimeError("backend roto")


@pytest.fixture(autouse=True)
def _clean_backend_config():
    reset_backends()
    yield
    unregister_backend("echo")
    unregister_backend("broken")
    config.set("AI_BACKEND", "litellm")
    reset_backends()


def test_event_rebuilds_clients():
    register_backend("echo", EchoBackend)
    config.set("AI_BACKEND", "echo")
    client = AIClient()
    assert client.backend.name == "echo"

    config.set("AI_BACKEND", "litellm")
    event_bus.emit(Events.AI_BACKEND_CHANGED, "litellm")
    assert client.backend.name == "litellm"


def test_use_backend_sets_config_and_emits():
    seen = []

    def listener(name):
        seen.append(name)

    event_bus.subscribe(Events.AI_BACKEND_CHANGED, listener)
    try:
        AIClient().use_backend("opencode")
    finally:
        event_bus.unsubscribe(Events.AI_BACKEND_CHANGED, listener)

    assert config.get("AI_BACKEND") == "opencode"
    assert seen == ["opencode"]
    assert "opencode" in available_backends()


def test_chat_completion_falls_back_to_litellm(monkeypatch):
    import ai.backend as backend_module

    register_backend("broken", BrokenBackend)
    config.set("AI_BACKEND", "broken")
    fake_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok", tool_calls=None))]
    )
    monkeypatch.setattr(backend_module.litellm, "completion", lambda **kwargs: fake_response)

    client = AIClient()
    response = client.chat_completion([], "test/model")
    assert response.choices[0].message.content == "ok"
    assert client.backend.name == "litellm"


pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def ctk_root():
    root = ctk.CTk()
    root.geometry("900x650")
    root.update()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


def test_settings_panel_updates_backend(monkeypatch, ctk_root):
    from ui.sidebar import AIModelSettingsWindow

    monkeypatch.setattr(config, "save", lambda: True)
    messages = []

    class Feedback:
        def show_success(self, text):
            messages.append(text)

        def show_error(self, text):
            messages.append(text)

    app = SimpleNamespace(
        settings_panel=SimpleNamespace(
            providers={},
            provider_var=tk.StringVar(value="Gemini"),
            ai_model_var=tk.StringVar(value="flash"),
            backend_var=tk.StringVar(value="litellm"),
        ),
        feedback=Feedback(),
    )
    window = AIModelSettingsWindow(ctk_root, app)
    ctk_root.update()
    try:
        window.update_backend("opencode")
        ctk_root.update()
        assert config.get("AI_BACKEND") == "opencode"
        assert "opencode" in window.backend_menu.get()
        assert any("opencode" in text for text in messages)
    finally:
        window.destroy()
        ctk_root.update()
