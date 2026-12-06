"""Tests del bucle CoT visible con streaming (T-041)."""
import json
from types import SimpleNamespace

import ai.agent as agent_module
import ai.client as client_module
from ai.agent import AIAgent, ThinkingStream, strip_thinking
from ai.client import AIClient
from ai.prompts import get_agent_system_prompt


def _response(content="", tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_strip_thinking_removes_closed_and_unclosed_blocks():
    text = "<thinking>plan</thinking>respuesta<thinking>sin cerrar"
    assert strip_thinking(text) == "respuesta"


def test_thinking_stream_handles_split_tags():
    events = []
    stream = ThinkingStream(lambda event, message: events.append((event, message)))
    for part in ("Antes <thi", "nking>Paso ", "uno</thi", "nking>Después"):
        stream.feed(part)
    stream.flush()

    text = "".join(message for event, message in events if event == "thinking_delta")
    assert text.strip() == "Paso uno"
    assert "Después" not in text


def test_call_llm_uses_streaming_when_enabled(monkeypatch):
    agent = AIAgent()
    seen = []

    class FakeClient:
        def stream_chat_completion(self, messages, model, tools=None, on_delta=None):
            seen.append((model, tools))
            on_delta("Penso ")
            on_delta("paso")
            return _response("hecho")

    agent.client = FakeClient()
    monkeypatch.setattr(
        agent_module.config,
        "get_bool",
        lambda key, default=False: True if key == "AI_COT_STREAM" else default,
    )
    monkeypatch.setattr(
        agent_module.config,
        "get",
        lambda key, default=None: "test/model" if key == "AI_MODEL" else default,
    )
    deltas = []
    response = agent._call_llm([], tools=[{"name": "x"}], on_delta=deltas.append)

    assert response.choices[0].message.content == "hecho"
    assert deltas == ["Penso ", "paso"]
    assert seen == [("test/model", [{"name": "x"}])]


def test_agent_emits_thinking_delta_and_strips_tags(monkeypatch, tmp_path):
    agent = AIAgent()
    answer = _response("<thinking>Analizo</thinking>Listo")

    def fake_llm(*args, **kwargs):
        on_delta = kwargs.get("on_delta")
        if on_delta:
            for part in ("<thi", "nking>Anal", "izo</thi", "nking>"):
                on_delta(part)
        return answer

    monkeypatch.setattr(agent, "_call_llm", fake_llm)
    events = []
    result = agent.start_task(
        "resolver",
        workspace_root=str(tmp_path),
        callback=lambda event, message: events.append((event, message)),
    )

    text = "".join(message for event, message in events if event == "thinking_delta")
    assert result == "Listo"
    assert "Analizo" in text
    assert all("<thinking>" not in str(message) for _, message in events)


def test_client_accumulates_streamed_tool_calls(monkeypatch):
    chunks = [
        SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="P", tool_calls=None))]),
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    delta=SimpleNamespace(
                        content=None,
                        tool_calls=[
                            SimpleNamespace(
                                index=0,
                                id="c1",
                                function=SimpleNamespace(name="fs_", arguments='{"path": "a.py"}'),
                            )
                        ],
                    )
                )
            ]
        ),
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    delta=SimpleNamespace(
                        content=None,
                        tool_calls=[
                            SimpleNamespace(index=0, id=None, function=SimpleNamespace(name="read_file", arguments=""))
                        ],
                    )
                )
            ]
        ),
    ]
    monkeypatch.setattr(client_module.litellm, "completion", lambda **kwargs: iter(chunks))
    deltas = []
    response = AIClient().stream_chat_completion([], "test/model", on_delta=deltas.append)
    message = response.choices[0].message

    assert message.content == "P"
    assert deltas == ["P"]
    assert len(message.tool_calls) == 1
    assert message.tool_calls[0].id == "c1"
    assert message.tool_calls[0].function.name == "fs_read_file"
    assert json.loads(message.tool_calls[0].function.arguments) == {"path": "a.py"}


def test_prompt_requests_short_thinking_blocks():
    prompt = get_agent_system_prompt("contexto")
    assert "<thinking>...</thinking>" in prompt
    assert "under 200 chars" in prompt
