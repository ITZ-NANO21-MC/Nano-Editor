"""Tests de errores del adaptador CLI de OpenCode."""
import json
import sys


def _failing_cli(tmp_path, error_line):
    script = tmp_path / "failing.py"
    script.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "print(json.dumps({'type': 'step_start', 'sessionID': 'ses_bad'}))\n"
        f"print(json.dumps({json.dumps(error_line)}))\n"
        "sys.exit(1)\n",
        encoding="utf-8",
    )
    return [sys.executable, str(script), "run"]


def test_error_message_includes_json_error(tmp_path):
    from ai.opencode_cli_backend import OpenCodeCliBackend

    backend = OpenCodeCliBackend(
        command=_failing_cli(tmp_path, {"type": "error", "message": "rate limit"}),
        model="opencode/hy4-flash-free",
    )
    try:
        backend.generate_content("hola", "opencode/hy4-flash-free")
    except RuntimeError as error:
        assert "rate limit" in str(error)
    else:
        raise AssertionError("debió fallar")
    assert backend._session_id is None
