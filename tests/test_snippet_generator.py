"""Tests de generación de snippets con IA (T-026)."""
import json
from types import SimpleNamespace

import pytest

from ai.snippet_generator import build_create_snippet_prompt, generate_snippet, save_snippet
from ai.tools import ToolRegistry
from core.snippets import load_snippet_file
from event_bus import Events, event_bus


def _response(content):
    message = SimpleNamespace(content=content)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_prompt_uses_minimal_context():
    prompt = build_create_snippet_prompt("python", "loop sobre items", "fori")
    assert "python" in prompt
    assert "loop sobre items" in prompt
    assert "fori" in prompt
    assert "JSON" in prompt
    assert "api_key" not in prompt.lower()


def test_generate_snippet_parses_ai_response(monkeypatch):
    payload = {
        "prefix": "fori",
        "body": "for ${1:i} in ${2:items}:\n    $0",
        "description": "Bucle for",
    }
    monkeypatch.setattr(
        "ai.snippet_generator.AIClient.chat_completion",
        lambda self, **kwargs: _response(json.dumps(payload)),
    )

    snippet = generate_snippet("loop sobre items", language="python")
    assert snippet.prefix == "fori"
    assert snippet.language == "python"
    assert "${1:i}" in snippet.body


def test_generate_snippet_rejects_errors_and_secrets(monkeypatch):
    monkeypatch.setattr(
        "ai.snippet_generator.AIClient.chat_completion",
        lambda self, **kwargs: _response("Error: 429 quota exceeded"),
    )
    with pytest.raises(ValueError):
        generate_snippet("algo")

    monkeypatch.setattr(
        "ai.snippet_generator.AIClient.chat_completion",
        lambda self, **kwargs: _response(
            json.dumps({"prefix": "bad", "body": "API_KEY=12345", "description": "x"})
        ),
    )
    with pytest.raises(ValueError):
        generate_snippet("algo")


def test_save_snippet_merges_workspace_library(tmp_path):
    from core.snippets import Snippet

    first = Snippet(prefix="fori", body="for $1 in $2", language="python")
    second = Snippet(prefix="fori", body="for ${1:i} in ${2:items}", language="python")
    target = save_snippet(first, str(tmp_path))
    save_snippet(second, str(tmp_path))

    snippets = load_snippet_file(target, "python")
    assert len(snippets) == 1
    assert snippets[0].body == second.body


def test_tool_creates_snippet_and_emits_event(monkeypatch, tmp_path):
    payload = {"prefix": "logi", "body": "print(${1:msg})", "description": "Imprimir"}
    monkeypatch.setattr(
        "ai.snippet_generator.AIClient.chat_completion",
        lambda self, **kwargs: _response(json.dumps(payload)),
    )

    registry = ToolRegistry()
    registry.workspace_root = str(tmp_path)
    received = []

    def listener(event):
        received.append(event)

    event_bus.subscribe(Events.SNIPPET_CREATED, listener)
    try:
        result = registry.create_snippet(
            "imprimir mensaje", language="python", prefix="logi"
        )
        data = json.loads(result)
        assert data["prefix"] == "logi"
        assert data["language"] == "python"
        assert received == [data]
        assert (tmp_path / ".nano" / "snippets" / "python.json").exists()
    finally:
        event_bus.unsubscribe(Events.SNIPPET_CREATED, listener)
        registry.dispose()
