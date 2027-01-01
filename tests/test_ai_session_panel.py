"""Tests del panel de sesión IA (vista unificada «IA Chat»)."""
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
