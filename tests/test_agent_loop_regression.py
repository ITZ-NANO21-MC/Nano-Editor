"""Tests de regresión del bucle y la salida del agente (T-048)."""
import json
from types import SimpleNamespace

from ai.agent import AIAgent
from ai.security import PermissionLevel


def _tool_call(name, arguments, call_id="call_1"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=arguments),
    )


def _response(content=None, tool_calls=None):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content, tool_calls=tool_calls)
            )
        ]
    )


def _agent(monkeypatch, level=PermissionLevel.AUTONOMOUS):
    agent = AIAgent()
    agent.security.level = level
    return agent


def test_max_steps_returns_without_final_answer(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    agent.max_steps = 3
    calls = {"n": 0}

    def fake_llm(*args, **kwargs):
        calls["n"] += 1
        return _response(content="")

    monkeypatch.setattr(agent, "_call_llm", fake_llm)
    result = agent.start_task("resolver", workspace_root=str(tmp_path))
    assert result == "Max steps reached."
    assert calls["n"] == 3


def test_failed_tool_blocks_early_final_answer(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    executed = []

    def fake_execute(name, arguments):
        executed.append(name)
        return "❌ Error: conexión caída" if len(executed) == 1 else "ok"

    monkeypatch.setattr(agent.tools, "execute_tool", fake_execute)
    responses = iter(
        [
            _response(tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')]),
            _response(content="Hecho"),
            _response(tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')]),
            _response(content="Completado"),
        ]
    )
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: next(responses))

    result = agent.start_task("leer a.py", workspace_root=str(tmp_path))
    assert result == "Completado"
    assert executed == ["fs_read_file", "fs_read_file"]


def test_invalid_tool_arguments_are_recorded_and_do_not_end_task(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    executed = []

    def fake_execute(name, arguments):
        executed.append((name, arguments))
        return "ok"

    monkeypatch.setattr(agent.tools, "execute_tool", fake_execute)
    responses = iter(
        [
            _response(tool_calls=[_tool_call("fs_read_file", "no-json")]),
            _response(content="Hecho"),
            _response(tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')]),
            _response(content="Completado"),
        ]
    )
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: next(responses))

    result = agent.start_task("leer a.py", workspace_root=str(tmp_path))
    plan = (tmp_path / ".nano" / "agent_task.md").read_text(encoding="utf-8")
    assert result == "Completado"
    assert executed == [("fs_read_file", {"path": "a.py"})]
    assert "Error processing tool call" in plan


def test_approval_denial_is_treated_as_failure(monkeypatch, tmp_path):
    agent = _agent(monkeypatch, level=PermissionLevel.SAFE)
    executed = []

    def fake_execute(name, arguments):
        executed.append(name)
        return "ok"

    monkeypatch.setattr(agent.tools, "execute_tool", fake_execute)
    responses = iter(
        [
            _response(
                tool_calls=[
                    _tool_call(
                        "fs_write_file",
                        json.dumps({"path": "a.py", "content": "x"}),
                    )
                ]
            ),
            _response(content="Hecho"),
            _response(tool_calls=[_tool_call("list_dir", '{"path": "."}')]),
            _response(content="Completado"),
        ]
    )
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: next(responses))

    approvals = []
    result = agent.start_task(
        "escribir a.py",
        workspace_root=str(tmp_path),
        approval_callback=lambda name, args: approvals.append(name) or False,
    )
    assert result == "Completado"
    assert approvals == ["fs_write_file"]
    assert executed == ["list_dir"]


def test_tool_call_content_is_stripped_before_history_and_trace(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    monkeypatch.setattr(agent.tools, "execute_tool", lambda name, args: "ok")
    responses = iter(
        [
            _response(
                content="<thinking>plan interno</thinking>Voy a leer",
                tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')],
            ),
            _response(content="Final"),
        ]
    )
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: next(responses))
    events = []

    result = agent.start_task(
        "leer a.py",
        workspace_root=str(tmp_path),
        callback=lambda event, message: events.append((event, message)),
    )
    assistant_contents = [
        item.get("content", "") for item in agent.history if item.get("role") == "assistant"
    ]

    assert result == "Final"
    assert all("<thinking>" not in content for content in assistant_contents)
    assert ("thought", "Voy a leer") in events
    assert ("answer", "Final") in events


def test_callback_event_sequence_for_successful_run(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    monkeypatch.setattr(agent.tools, "execute_tool", lambda name, args: "ok")
    responses = iter(
        [
            _response(tool_calls=[_tool_call("list_dir", '{"path": "."}')]),
            _response(content="Listo"),
        ]
    )
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: next(responses))
    events = []

    agent.start_task(
        "listar",
        workspace_root=str(tmp_path),
        callback=lambda event, message: events.append(event),
    )

    def first(name):
        return events.index(name)

    assert first("thinking") < first("tool") < first("plan_updated")
    assert first("plan_updated") < first("thought") < first("answer")
    assert events.count("answer") == 1
