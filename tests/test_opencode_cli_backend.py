"""Tests del adaptador CLI genérico para OpenCode."""
import json
import sys

from ai.cli_contract import CliSpec
from ai.opencode_cli_backend import OpenCodeCliBackend


def _fake_cli(tmp_path):
    script = tmp_path / "fake_opencode.py"
    script.write_text(
        "#!/usr/bin/env python3\n"
        "import json, pathlib, sys\n"
        "args = sys.argv[1:]\n"
        "pathlib.Path(sys.argv[0]).with_name('args.json').write_text(json.dumps(args))\n"
        "print(json.dumps({'type': 'step_start', 'sessionID': 'ses_test'}))\n"
        "print(json.dumps({'type': 'text', 'sessionID': 'ses_test',"
        " 'part': {'type': 'text', 'text': 'hola '}}))\n"
        "print(json.dumps({'type': 'text', 'sessionID': 'ses_test',"
        " 'part': {'type': 'text', 'text': 'mundo'}}))\n"
        "print(json.dumps({'type': 'step_finish', 'reason': 'stop'}))\n",
        encoding="utf-8",
    )
    return script


def test_generate_content_parses_jsonl_and_calls_callback(tmp_path):
    script = _fake_cli(tmp_path)
    backend = OpenCodeCliBackend(
        command=[sys.executable, str(script), "run"],
        workspace_root=str(tmp_path),
        model="opencode/hy4-flash-free",
    )
    chunks = []
    result = backend.generate_content("di hola", "opencode/hy4-flash-free", callback=chunks.append)
    assert result == "hola mundo"
    assert chunks == ["hola ", "mundo"]
    args = json.loads((tmp_path / "args.json").read_text())
    assert "run" in args
    assert "--format" in args and "json" in args
    assert args[args.index("--model") + 1] == "opencode/hy4-flash-free"


def test_session_id_is_reused_on_next_call(tmp_path):
    script = _fake_cli(tmp_path)
    backend = OpenCodeCliBackend(
        command=[sys.executable, str(script), "run"], workspace_root=str(tmp_path)
    )
    backend.generate_content("uno", "opencode/hy4-flash-free")
    backend.generate_content("dos", "opencode/hy4-flash-free")
    args = json.loads((tmp_path / "args.json").read_text())
    assert args[args.index("--session") + 1] == "ses_test"


def test_cli_spec_defaults():
    spec = CliSpec(name="opencode", command=["opencode", "run"])
    assert spec.model_flag == "--model"
    assert spec.output_format == "json"
