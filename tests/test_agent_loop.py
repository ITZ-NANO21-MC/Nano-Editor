"""Tests del bucle de tool_calls del agente (T-036)."""
from types import SimpleNamespace

from ai.agent import AIAgent, GoalTracker
from ai.prompts import get_agent_system_prompt
from ai.security import PermissionLevel


def _tool_call(name, arguments, call_id="call_1"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=arguments),
    )


def _response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def _agent(monkeypatch):
    agent = AIAgent()
    agent.security.level = PermissionLevel.AUTONOMOUS
    return agent


def test_goal_tracker_detects_recent_tool_failure():
    tracker = GoalTracker("goal", max_steps=3)
    tracker.begin_step()
    assert not tracker.has_recent_failure
    tracker.record_tool("fs_read_file", "❌ Error: File not found")
    assert tracker.has_recent_failure
    tracker.begin_step()
    assert tracker.has_recent_failure
    tracker.record_tool("fs_read_file", "contenido")
    assert not tracker.has_recent_failure
    assert len(tracker.failures) == 1


def test_loop_keeps_calling_tools_until_goal_achieved(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    executed = []

    def fake_execute(name, arguments):
        executed.append((name, arguments))
        return "contenido"

    monkeypatch.setattr(agent.tools, "execute_tool", fake_execute)

    responses = [
        _response(tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')]),
        _response(content="Hecho"),
    ]
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: responses.pop(0))

    result = agent.start_task("lee a.py", workspace_root=str(tmp_path))
    assert result == "Hecho"
    assert executed == [("fs_read_file", {"path": "a.py"})]
    assert any(item.get("role") == "tool" for item in agent.history)
    plan_file = tmp_path / ".nano" / "agent_task.md"
    assert plan_file.exists()
    plan_text = plan_file.read_text(encoding="utf-8")
    assert "fs_read_file:" in plan_text
    assert "Objetivo verificado" in plan_text
    assert responses == []


def test_loop_retries_after_failed_tool(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    executed = []

    def fake_execute(name, arguments):
        executed.append(name)
        if len(executed) == 1:
            return "❌ Error: File not found: a.py"
        return "contenido"

    monkeypatch.setattr(agent.tools, "execute_tool", fake_execute)

    responses = [
        _response(tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')]),
        _response(content="Hecho"),
        _response(tool_calls=[_tool_call("fs_read_file", '{"path": "a.py"}')]),
        _response(content="Completado"),
    ]
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: responses.pop(0))

    result = agent.start_task("lee a.py", workspace_root=str(tmp_path))
    assert result == "Completado"
    assert executed == ["fs_read_file", "fs_read_file"]
    assert responses == []


def test_unresolved_file_blocks_premature_success(monkeypatch, tmp_path):
    agent = _agent(monkeypatch)
    agent.max_steps = 3
    monkeypatch.setattr(
        agent.tools,
        "execute_tool",
        lambda name, arguments: "❌ Error: File not found: missing.py",
    )

    responses = [_response(tool_calls=[_tool_call("fs_read_file", '{"path": "missing.py"}')])]
    calls = {"n": 0}

    def fake_llm(*args, **kwargs):
        calls["n"] += 1
        if responses:
            return responses.pop(0)
        return _response(content="Hecho")

    monkeypatch.setattr(agent, "_call_llm", fake_llm)

    result = agent.start_task("lee missing.py", workspace_root=str(tmp_path))
    assert "No pude completar" in result
    assert "missing.py" in result
    assert calls["n"] == 3


def test_prompt_requires_visible_task_plan():
    prompt = get_agent_system_prompt("contexto")
    assert "MANDATORY FIRST STEP" not in prompt
    assert ".nano/agent_task.md" in prompt
    assert "immediately after the action" in prompt
