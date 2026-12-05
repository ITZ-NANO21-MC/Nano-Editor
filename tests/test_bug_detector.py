"""Tests de detección automática de fallos de terminal (T-042)."""
import json
from types import SimpleNamespace

from ai.agent import AIAgent
from ai.bug_detector import detect_terminal_bug
from ai.security import PermissionLevel
from ai.tools import ToolRegistry
from event_bus import Events, event_bus


def test_detect_python_traceback():
    output = (
        "Traceback (most recent call last):\n"
        '  File "/tmp/app.py", line 12, in <module>\n'
        "    import missing_pkg\n"
        "ModuleNotFoundError: No module named 'missing_pkg'\n"
    )
    bug = detect_terminal_bug(output)
    assert bug is not None
    assert bug.kind == "missing_dependency"
    assert "/tmp/app.py" in bug.file
    assert bug.line == 12
    assert "missing_pkg" in bug.message


def test_detect_pytest_failure():
    bug = detect_terminal_bug("FAILED tests/test_api.py::test_get - AssertionError: expected 200")
    assert bug is not None
    assert bug.kind == "test_failure"
    assert "tests/test_api.py::test_get" in bug.file
    assert "AssertionError" in bug.message


def test_detect_syntax_and_missing_file():
    syntax = detect_terminal_bug('  File "main.py", line 4\nSyntaxError: invalid syntax')
    assert syntax is not None
    assert syntax.kind == "syntax_error"
    assert syntax.line == 4

    missing = detect_terminal_bug("FileNotFoundError: [Errno 2] No such file or directory: 'data.json'")
    assert missing is not None
    assert missing.kind == "missing_file"
    assert "data.json" in missing.message


def test_no_bug_for_normal_output():
    assert detect_terminal_bug("✅ Command started in background. ID: abc123") is None
    assert detect_terminal_bug("") is None


def test_tool_reports_bug_and_emits_event():
    tools = ToolRegistry()
    received = []

    def listener(payload):
        received.append(payload)

    event_bus.subscribe(Events.BUG_DETECTED, listener)
    try:
        result = tools.detect_terminal_bug("RuntimeError: boom")
        payload = json.loads(result)
        assert payload["kind"] == "runtime_error"
        assert payload["message"] == "RuntimeError: boom"
        assert received == [payload]
    finally:
        event_bus.unsubscribe(Events.BUG_DETECTED, listener)
        tools.dispose()


def test_agent_auto_detects_terminal_bug(monkeypatch, tmp_path):
    agent = AIAgent()
    agent.security.level = PermissionLevel.AUTONOMOUS

    monkeypatch.setattr(
        agent.tools,
        "execute_tool",
        lambda name, arguments: 'Traceback (most recent call last):\n  File "app.py", line 3\nValueError: bad input',
    )
    responses = [
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=None,
                        tool_calls=[SimpleNamespace(
                            id="call_1",
                            function=SimpleNamespace(
                                name="terminal_run",
                                arguments='{"command": "python app.py"}',
                            ),
                        )],
                    )
                )
            ]
        ),
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="Corregido", tool_calls=None)
                )
            ]
        ),
    ]
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: responses.pop(0))

    events = []
    result = agent.start_task(
        "ejecutar app.py",
        workspace_root=str(tmp_path),
        callback=lambda event, message: events.append((event, message)),
    )

    assert result == "Corregido"
    assert agent.last_bug is not None
    assert agent.last_bug.kind == "runtime_error"
    assert any(event == "bug" and "ValueError" in message for event, message in events)
    plan_text = (tmp_path / ".nano" / "agent_task.md").read_text(encoding="utf-8")
    assert "bug detectado" in plan_text
