"""Tests del panel de sesión IA (vista unificada «IA Chat»)."""
import os
import sys

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere DISPLAY")


@pytest.fixture(scope="module")
def root():
    import customtkinter as ctk

    app = ctk.CTk()
    app.withdraw()
    yield app
    app.destroy()


def _fake_cli(tmp_path):
    script = tmp_path / "fake_opencode.py"
    script.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "print(json.dumps({'type': 'text', 'sessionID': 'ses_test',"
        " 'part': {'type': 'text', 'text': 'respuesta'}}))\n"
        "print(json.dumps({'type': 'step_finish', 'reason': 'stop'}))\n",
        encoding="utf-8",
    )
    return [sys.executable, str(script), "run"]


def test_opencode_cli_sends_prompt_and_shows_response(root, tmp_path):
    from ui.ai_session_panel import AISessionPanel

    panel = AISessionPanel(root, gemini_client=object(), context_provider=lambda: "", app=None)
    try:
        panel.configure_opencode(command=_fake_cli(tmp_path), model="opencode/hy4-flash-free")
        assert panel.mode == "opencode-cli"
        texto = "".join(panel.chat_client.run_gemini_stream("hola"))
        assert "respuesta" in texto
    finally:
        panel.destroy()


def test_acp_events_render_structured_cards(root):
    from event_bus import Events, event_bus
    from ui.ai_session_panel import AISessionPanel

    panel = AISessionPanel(root, gemini_client=object(), context_provider=lambda: "", app=None)
    try:
        event_bus.emit(Events.OPENCODE_UPDATE, {
            "sessionId": "s1", "sessionUpdate": "agent_thought_chunk", "text": "Penso en el diff",
        })
        event_bus.emit(Events.OPENCODE_UPDATE, {
            "sessionId": "s1", "sessionUpdate": "agent_message_chunk", "text": "Respuesta final",
        })
        event_bus.emit(Events.OPENCODE_UPDATE, {
            "sessionId": "s1", "sessionUpdate": "tool_call",
            "toolCallId": "tc-1", "title": "edit ai/client.py", "kind": "edit",
            "status": "in_progress", "rawInput": {"filePath": "ai/client.py"},
        })
        event_bus.emit(Events.OPENCODE_UPDATE, {
            "sessionId": "s1", "sessionUpdate": "tool_call_update",
            "toolCallId": "tc-1", "status": "completed", "rawOutput": {"output": "ok"},
        })
        event_bus.emit(Events.OPENCODE_UPDATE, {
            "sessionId": "s1", "sessionUpdate": "permission_request",
            "toolCallId": "tc-2", "message": "Ejecutar pytest",
            "options": [{"optionId": "allow-once", "kind": "allow_once"}],
        })
        event_bus.emit(Events.OPENCODE_PERMISSION_RESOLVED, {
            "sessionId": "s1", "toolCallId": "tc-2", "outcome": {"outcome": "selected", "optionId": "allow-once"},
        })
        for _ in range(100):
            root.update()
            if len(panel.event_cards) >= 3:
                break

        texts = [card.summary + " " + card.detail_text for card in panel.event_cards.values()]
        assert any("Penso en el diff" in t for t in texts)
        assert any("edit ai/client.py" in t and "ai/client.py" in t for t in texts)
        assert any("Ejecutar pytest" in t and "✅" in t for t in texts)
        assert all("Respuesta final" not in t for t in texts)
        assert any(hasattr(card, "toggle") for card in panel.event_cards.values())
    finally:
        panel.destroy()


def test_slash_command_autocomplete_and_expansion(root, tmp_path):
    from event_bus import Events, event_bus
    from ui.ai_session_panel import AISessionPanel

    commands = tmp_path / ".opencode" / "commands"
    commands.mkdir(parents=True)
    (commands / "verify.md").write_text(
        "---\ndescription: Verificar una tarea\n---\nEjecuta /verify sobre $ARGUMENTS\n",
        encoding="utf-8",
    )
    panel = AISessionPanel(root, gemini_client=object(), context_provider=lambda: "", app=None)
    panel.command_registry.project_dir = commands
    panel.command_registry.reload()
    try:
        assert panel.slash_suggestions("/ver") == [("/verify", "Verificar una tarea")]
        panel.gemini_panel.input_entry.insert(0, "/ver")
        panel._complete_slash()
        assert panel.gemini_panel.input_entry.get() == "/verify "

        event_bus.emit(Events.OPENCODE_COMMANDS_UPDATED, {
            "sessionId": "s1", "commands": ["acp-solo-cmd"],
        })
        assert panel.command_registry.get("acp-solo-cmd").source == "acp"
        assert panel.expand_slash_input("/verify T-106") == "Ejecuta /verify sobre T-106"
        assert panel.expand_slash_input("pregunta normal") == "pregunta normal"
    finally:
        panel.destroy()
