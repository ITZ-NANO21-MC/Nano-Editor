"""T-104: vista única «IA Chat» con 4 backends y contexto para el Nano-Agent."""
import os

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere DISPLAY")


@pytest.fixture(scope="module")
def root():
    import customtkinter as ctk

    app = ctk.CTk()
    app.withdraw()
    yield app
    app.destroy()


def _panel(root, app=None):
    from ui.ai_session_panel import AISessionPanel

    return AISessionPanel(root, gemini_client=object(), context_provider=lambda: "", app=app)


def test_single_ia_chat_view_with_backend_selector(root):
    from ai.backend import available_backends
    from ui.ai_session_panel import _BACKEND_LABELS, _BACKEND_ORDER

    panel = _panel(root)
    try:
        assert not hasattr(panel, "tabs"), "no debe quedar el CTkTabview de dos pestañas"
        assert panel.title_label.cget("text") == "IA Chat"
        values = list(panel.backend_selector.cget("values"))
        expected = [_BACKEND_LABELS[name] for name in _BACKEND_ORDER if name in available_backends()]
        assert values == expected
        assert "OpenCode ACP" in values and "OpenCode CLI" in values
        assert panel.include_context_var.get() is True
        assert panel.gemini_panel is not None
    finally:
        panel.destroy()


def test_no_misleading_gemini_labels(root):
    panel = _panel(root)
    try:
        texts = [widget.cget("text") for widget in panel.gemini_panel.content.winfo_children()]
        welcome = " ".join(texts)
        assert "Asistente IA" in welcome
        assert "Gemini" not in welcome
        assert "Gemini" not in str(panel.gemini_panel.input_entry.cget("placeholder_text"))
    finally:
        panel.destroy()


def test_backend_selector_switches_four_backends(root):
    from ui.ai_session_panel import _BACKEND_LABELS

    panel = _panel(root)
    try:
        for name in panel.available_backend_names:
            panel.set_mode(name)
            assert panel.mode == name
            assert panel.backend_selector.get() == _BACKEND_LABELS[name]
            assert panel.chat_client.backend_name == name
        panel.set_mode("OpenCode")
        assert panel.mode == "opencode"
    finally:
        panel.destroy()


def test_pinned_backend_survives_global_backend_change(root):
    from event_bus import Events, event_bus

    panel = _panel(root)
    try:
        panel.set_mode("opencode")
        event_bus.emit(Events.AI_BACKEND_CHANGED, "litellm")
        assert panel.mode == "opencode"
        assert panel.chat_client.backend_name == "opencode"
    finally:
        panel.destroy()


def test_context_implicit_and_project_mode_explicit_button(root):
    class FakeApp:
        ai_file_ops = object()

    panel = _panel(root, app=FakeApp())
    try:
        assert panel.gemini_panel.include_context is True
        assert not hasattr(panel.gemini_panel, "context_checkbox")
        assert not hasattr(panel.gemini_panel, "project_mode_checkbox")
        assert panel.project_mode_btn.cget("state") == "normal"
        assert panel.gemini_panel.project_mode is False

        panel.toggle_project_mode()
        assert panel.gemini_panel.project_mode is True
        assert "ON" in str(panel.project_mode_btn.cget("text"))

        panel.toggle_project_mode()
        assert panel.gemini_panel.project_mode is False
    finally:
        panel.destroy()


def test_project_mode_button_disabled_without_file_ops(root):
    panel = _panel(root, app=None)
    try:
        assert panel.project_mode_btn.cget("state") == "disabled"
        assert panel.context_indicator.cget("text") == "📁 contexto"
    finally:
        panel.destroy()


def test_acp_thinking_is_hidden_from_chat():
    from ui.gemini_client import GeminiClient

    class FakeAcpBackend:
        name = "opencode"

        def stream_content(self, prompt, model):
            yield "<thinking>Penso</thinking>"
            yield "Hola mundo"

    client = GeminiClient(backend=FakeAcpBackend())
    assert "".join(client.run_gemini_stream("hola")) == "Hola mundo"


def test_delegate_to_agent_sends_active_prompt(root):
    class FakeEntry:
        def __init__(self):
            self.value = ""

        def delete(self, start, end):
            self.value = ""

        def insert(self, index, text):
            self.value = text

        def get(self):
            return self.value

    class FakeAgentPanel:
        def __init__(self):
            self.goal_entry = FakeEntry()
            self.started = 0

        def start_agent(self):
            self.started += 1

    class FakeApp:
        def __init__(self):
            self.agent_panel = FakeAgentPanel()

    app = FakeApp()
    panel = _panel(root, app=app)
    try:
        panel.gemini_panel.input_entry.insert(0, "arregla el parser")
        assert panel.delegate_to_agent() is True
        assert app.agent_panel.goal_entry.get() == "arregla el parser"
        assert app.agent_panel.started == 1
        assert panel.gemini_panel.input_entry.get() == ""
    finally:
        panel.destroy()


def test_delegate_includes_chat_context_and_transcript(root, tmp_path):
    class FakeEntry:
        def __init__(self):
            self.value = ""

        def delete(self, start, end):
            self.value = ""

        def insert(self, index, text):
            self.value = text

        def get(self):
            return self.value

    class FakeAgentPanel:
        def __init__(self):
            self.goal_entry = FakeEntry()
            self.started = 0

        def start_agent(self):
            self.started += 1

    class FakeApp:
        def __init__(self):
            self.agent_panel = FakeAgentPanel()
            self.workspace_manager = type("WM", (), {"folders": [str(tmp_path)]})()

    app = FakeApp()
    panel = _panel(root, app=app)
    try:
        panel.gemini_panel.chat_history = [
            {"role": "user", "content": "Quiero migrar el módulo de tokens"},
            {"role": "gemini", "content": "Conviene crear ai/tokens.py y reutilizar el parser actual"},
        ]
        panel.gemini_panel.input_entry.insert(0, "hazlo")
        assert panel.delegate_to_agent() is True
        goal = app.agent_panel.goal_entry.get()
        assert goal.startswith("hazlo")
        assert "migrar el módulo de tokens" in goal
        assert "ai/tokens.py" in goal
        assert "OpenCode ACP" in goal or "LiteLLM" in goal
        transcript = tmp_path / ".nano" / "chat" / "last_chat_context.md"
        assert transcript.is_file()
        assert "ai/tokens.py" in transcript.read_text(encoding="utf-8")
        assert str(transcript) in goal
        assert app.agent_panel.started == 1
    finally:
        panel.destroy()


def test_delegate_can_skip_context(root, tmp_path):
    class FakeEntry:
        def __init__(self):
            self.value = ""

        def delete(self, start, end):
            self.value = ""

        def insert(self, index, text):
            self.value = text

        def get(self):
            return self.value

    class FakeApp:
        def __init__(self):
            self.agent_panel = type("AP", (), {"goal_entry": FakeEntry(), "start_agent": lambda self: None})()
            self.workspace_manager = type("WM", (), {"folders": [str(tmp_path)]})()

    panel = _panel(root, app=FakeApp())
    try:
        panel.gemini_panel.chat_history = [{"role": "user", "content": "contexto previo"}]
        panel.include_context_var.set(False)
        panel.gemini_panel.input_entry.insert(0, "solo esto")
        assert panel.delegate_to_agent() is True
        assert panel.app.agent_panel.goal_entry.get() == "solo esto"
    finally:
        panel.destroy()


def test_view_in_chat_restores_chat_panel(root):
    class FakeApp:
        def __init__(self):
            self.agent_panel = object()

    app = FakeApp()
    panel = _panel(root, app=app)
    try:
        app.gemini_panel = panel
        panel.grid(row=0, column=0)
        panel.grid_remove()
        assert panel.show_chat() is True
        assert panel.grid_info()
    finally:
        panel.destroy()


def test_view_in_chat_uses_sidebar_toggle(root):
    import customtkinter as ctk

    class FakeSidebar:
        def __init__(self):
            self.show_ai_var = ctk.BooleanVar(value=False)
            self.panels_updated = 0
            self.on_update = lambda: None

        def update_panels(self):
            self.panels_updated += 1
            self.on_update()

    class FakeApp:
        def __init__(self):
            self.agent_panel = object()
            self.sidebar = FakeSidebar()

    app = FakeApp()
    panel = _panel(root, app=app)
    try:
        app.gemini_panel = panel
        app.sidebar.on_update = lambda: panel.grid(row=2, column=0)
        panel.grid_remove()
        assert panel.show_chat() is True
        assert app.sidebar.show_ai_var.get() is True
        assert app.sidebar.panels_updated == 1
        assert panel.grid_info()
    finally:
        panel.destroy()
