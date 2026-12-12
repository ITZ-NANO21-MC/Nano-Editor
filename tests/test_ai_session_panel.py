"""Tests del panel de sesión IA (modo OpenCode)."""
import os
import sys
import time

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


def test_opencode_tab_sends_prompt_and_shows_response(root, tmp_path):
    from ui.ai_session_panel import AISessionPanel

    panel = AISessionPanel(root, gemini_client=object(), context_provider=lambda: "", app=None)
    try:
        panel.configure_opencode(command=_fake_cli(tmp_path), model="opencode/hy4-flash-free")
        panel.set_mode("OpenCode")
        panel.opencode_input.insert(0, "hola")
        panel._send_prompt()
        for _ in range(100):
            root.update()
            time.sleep(0.02)
            if "respuesta" in panel.opencode_output.get("1.0", "end"):
                break
        assert "respuesta" in panel.opencode_output.get("1.0", "end")
    finally:
        panel.destroy()
