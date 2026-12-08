"""Tests del catálogo de modelos y GROQ_API_KEY (T-055)."""
import json
import os

import pytest
import tkinter as tk

import ui.sidebar as sidebar
from ai.backend import LiteLLMBackend
from ai.model_catalog import api_key_env, catalog_for, fetch_live_models, local_models
from config import config
from event_bus import Events, event_bus


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_local_models_are_limited_and_normalized():
    groq = local_models("Groq", limit=5)
    assert len(groq) == 5
    assert all(model.startswith("groq/") for model in groq)
    assert all("image" not in model.lower() for model in groq)
    assert local_models("Desconocido") == []


def test_groq_api_key_is_exposed():
    assert api_key_env("Groq") == "GROQ_API_KEY"
    config.set("GROQ_API_KEY", "test-key")
    try:
        assert LiteLLMBackend()._get_api_key("groq/llama") == "test-key"
    finally:
        config.set("GROQ_API_KEY", "")


def test_fetch_live_models_uses_groq_key(monkeypatch):
    config.set("GROQ_API_KEY", "test-key")
    captured = {}

    def opener(request, timeout=None):
        captured["url"] = request.full_url
        captured["auth"] = request.headers.get("Authorization")
        return FakeResponse({"data": [{"id": "llama-3.3-70b"}, {"id": "image-model"}]})

    try:
        models = fetch_live_models("Groq", opener=opener, timeout=5)
    finally:
        config.set("GROQ_API_KEY", "")

    assert models == ["groq/llama-3.3-70b"]
    assert captured["url"] == "https://api.groq.com/openai/v1/models"
    assert captured["auth"] == "Bearer test-key"
    assert "test-key" not in " ".join(models)


def test_fetch_live_models_parses_gemini(monkeypatch):
    config.set("GEMINI_API_KEY", "test-key")

    def opener(request, timeout=None):
        assert request.headers.get("X-goog-api-key") == "test-key"
        return FakeResponse({"models": [{"name": "models/gemini-2.5-flash"}]})

    try:
        assert fetch_live_models("Gemini", opener=opener) == ["gemini/gemini-2.5-flash"]
    finally:
        config.set("GEMINI_API_KEY", "")


def test_missing_key_raises_and_catalog_falls_back(monkeypatch):
    config.set("GROQ_API_KEY", "")
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        fetch_live_models("Groq")

    models, source = catalog_for("Groq", opener=lambda *a, **k: None)
    assert source == "local"
    assert models


pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def ctk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("900x650")
    root.update()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


def test_settings_refresh_models(monkeypatch, ctk_root):
    from types import SimpleNamespace

    monkeypatch.setattr(
        sidebar,
        "catalog_for",
        lambda provider, prefer_live=True, opener=None: (["groq/modelo-vivo"], "live"),
    )
    seen = []

    class Feedback:
        def show_success(self, text):
            seen.append(text)

        def show_error(self, text):
            seen.append(text)

    app = SimpleNamespace(
        settings_panel=SimpleNamespace(
            providers={},
            provider_var=tk.StringVar(value="Groq"),
            ai_model_var=tk.StringVar(value=""),
            backend_var=tk.StringVar(value="litellm"),
        ),
        feedback=Feedback(),
    )
    window = sidebar.AIModelSettingsWindow(ctk_root, app)
    ctk_root.update()
    try:
        seen_events = []

        def listener(payload):
            seen_events.append(payload)

        event_bus.subscribe(Events.MODEL_CATALOG_UPDATED, listener)
        try:
            window.refresh_models()
            ctk_root.update()
        finally:
            event_bus.unsubscribe(Events.MODEL_CATALOG_UPDATED, listener)

        assert "groq/modelo-vivo" in window.ai_model_menu.get()
        assert "live" in window.model_status.cget("text")
        assert seen_events == [{"provider": "Groq", "source": "live", "count": 1}]
    finally:
        window.destroy()
        ctk_root.update()
