"""Tests de explicación dinámica de errores de terminal (T-043)."""
import json
from types import SimpleNamespace

from ai.agent import AIAgent
from ai.bug_detector import BugDetection, detect_terminal_bug
from ai.bug_explainer import explain_bug
from ai.security import PermissionLevel
from ai.tools import ToolRegistry
from event_bus import Events, event_bus


def test_explain_missing_dependency():
    bug = BugDetection(
        kind="missing_dependency",
        message="Falta el módulo requests",
        file="app.py",
        line=3,
    )
    explanation = explain_bug(bug)
    assert "requests" in explanation.cause
    assert any("Instalar requests" in action for action in explanation.actions)
    assert "app.py:3" in explanation.cause


def test_explain_syntax_error_includes_line():
    bug = BugDetection(kind="syntax_error", message="invalid syntax", file="main.py", line=4)
    explanation = explain_bug(bug)
    assert "línea 4" in " ".join(explanation.actions)
    assert "main.py:4" in explanation.cause


def test_explain_test_failure():
    bug = BugDetection(
        kind="test_failure",
        message="AssertionError: expected 200",
        file="tests/test_api.py::test_get",
    )
    explanation = explain_bug(bug)
    assert "tests/test_api.py::test_get" in explanation.cause
    assert len(explanation.actions) >= 2


def test_tool_emits_explanation_event():
    tools = ToolRegistry()
    received = []

    def listener(payload):
        received.append(payload)

    event_bus.subscribe(Events.BUG_EXPLAINED, listener)
    try:
        result = tools.explain_terminal_error("ModuleNotFoundError: No module named 'yaml'")
        payload = json.loads(result)
        assert payload["title"] == "Dependencia no disponible"
        assert received == [payload]
    finally:
        event_bus.unsubscribe(Events.BUG_EXPLAINED, listener)
        tools.dispose()


def test_agent_explains_detected_bug(monkeypatch, tmp_path):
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
            choices=[SimpleNamespace(message=SimpleNamespace(content="Corregido", tool_calls=None))]
        ),
    ]
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: responses.pop(0))

    events = []
    agent.start_task(
        "ejecutar app.py",
        workspace_root=str(tmp_path),
        callback=lambda event, message: events.append((event, message)),
    )

    assert agent.last_bug is not None
    assert agent.last_bug_explanation is not None
    assert agent.last_bug_explanation.title == "Error en tiempo de ejecución"
    assert any(event == "bug_explanation" for event, _ in events)
    plan_text = (tmp_path / ".nano" / "agent_task.md").read_text(encoding="utf-8")
    assert "explicación:" in plan_text
