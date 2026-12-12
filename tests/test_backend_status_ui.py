"""Tests de los avisos de estado del backend en la UI."""
import os

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere DISPLAY")


def _stub_app(ctk):
    class StubSettingsPanel:
        def __init__(self):
            self.providers = {"Gemini": ["gemini/gemini-2.0-flash"]}
            self.backend_var = ctk.StringVar(value="litellm")
            self.provider_var = ctk.StringVar(value="Gemini")
            self.ai_model_var = ctk.StringVar(value="gemini/gemini-2.0-flash")

        def update_provider_models(self, provider):
            return None

        def update_ai_model(self, choice):
            return None

    class StubApp:
        def __init__(self):
            self.settings_panel = StubSettingsPanel()
            self.feedback = None

    return StubApp()


def test_settings_shows_fallback_chain(root=None):
    import customtkinter as ctk
    from ui.sidebar import AIModelSettingsWindow

    class StubSettingsPanel:
        def __init__(self):
            self.providers = {"Gemini": ["gemini/gemini-2.0-flash"]}
            self.backend_var = ctk.StringVar(value="litellm")
            self.provider_var = ctk.StringVar(value="Gemini")
            self.ai_model_var = ctk.StringVar(value="gemini/gemini-2.0-flash")

        def update_provider_models(self, provider):
            return None

        def update_ai_model(self, choice):
            return None

    class StubApp:
        def __init__(self):
            self.settings_panel = StubSettingsPanel()
            self.feedback = None

    root = ctk.CTk()
    root.withdraw()
    app = StubApp()
    win = AIModelSettingsWindow(root, app)
    try:
        text = win.backend_status.cget("text")
        assert "ACP" in text and "CLI" in text and "SDK" in text and "LiteLLM" in text
    finally:
        win.destroy()
        root.destroy()


def test_ai_settings_scrolls_and_hides_api_key_for_opencode(monkeypatch):
    import customtkinter as ctk
    import ui.sidebar as sidebar_module
    from ui.sidebar import AIModelSettingsWindow

    monkeypatch.setattr(
        sidebar_module, "list_models",
        lambda: {"opencode": ["opencode/hy4-flash-free"]},
    )
    root = ctk.CTk()
    root.withdraw()
    app = _stub_app(ctk)
    app.settings_panel.backend_var.set("opencode-cli")
    win = AIModelSettingsWindow(root, app)
    try:
        assert isinstance(win.content_frame, ctk.CTkScrollableFrame)
        for _ in range(50):
            root.update()
            if win._opencode_catalog is not None:
                break
        assert not win.api_key_frame.winfo_ismapped()
    finally:
        win.destroy()
        root.destroy()


def test_role_backend_selector_persists(monkeypatch):
    import config as config_module
    import customtkinter as ctk
    from ui.sidebar import AIModelSettingsWindow

    calls = []
    monkeypatch.setattr(
        config_module.config, "set", lambda key, value: calls.append((key, value)) or True
    )
    root = ctk.CTk()
    root.withdraw()
    win = AIModelSettingsWindow(root, _stub_app(ctk))
    try:
        assert "AGENT_BACKEND" in win.role_vars
        assert "SNIPPET_BACKEND" in win.role_vars
        win._set_role_backend("AUTOCOMPLETE_BACKEND", "litellm")
        assert ("AUTOCOMPLETE_BACKEND", "litellm") in calls
        win.backend_var.set("opencode-cli")
        win.update_ai_model("opencode/claude-sonnet-5-5")
        assert ("OPENCODE_MODEL", "opencode/claude-sonnet-5-5") in calls
    finally:
        win.destroy()
        root.destroy()
