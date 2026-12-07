"""Tests del tool code_review (T-047)."""
import json
from types import SimpleNamespace

import ai.tools as ai_tools
from ai.code_reviewer import redact_secrets, review_code
from ai.tools import ToolRegistry
from event_bus import Events, event_bus


def _response(content):
    message = SimpleNamespace(content=content, tool_calls=None)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_redact_secrets_hides_credentials():
    text = "API_KEY='super-secret'\npassword=hunter2\nprint('ok')"
    cleaned = redact_secrets(text)
    assert "super-secret" not in cleaned
    assert "hunter2" not in cleaned
    assert "API_KEY=***" in cleaned
    assert "print('ok')" in cleaned


def test_review_code_sends_minimal_prompt_and_normalizes(monkeypatch, tmp_path):
    (tmp_path / "sample.py").write_text(
        "API_KEY='super-secret'\ndef suma(a, b):\n    return a - b\n",
        encoding="utf-8",
    )
    captured = {}

    class FakeClient:
        def chat_completion(self, messages, model):
            captured["messages"] = messages
            captured["model"] = model
            return _response(
                json.dumps(
                    {
                        "findings": [
                            {"severity": "HIGH", "line": 3, "message": "Operación sospechosa"},
                            {"severity": "critical", "line": 0, "message": "Severity inválida"},
                            {"message": ""},
                        ]
                    }
                )
            )

    result = json.loads(
        review_code(
            "sample.py",
            focus="seguridad",
            workspace_root=str(tmp_path),
            client=FakeClient(),
            model="test/model",
        )
    )
    prompt = captured["messages"][0]["content"]

    assert captured["model"] == "test/model"
    assert "sample.py" in prompt
    assert "seguridad" in prompt
    assert "super-secret" not in prompt
    assert "API_KEY=***" in prompt
    assert len(captured["messages"]) == 1
    assert result["summary"] == "2 hallazgos"
    assert [item["severity"] for item in result["findings"]] == ["high", "low"]


def test_review_code_rejects_secret_and_outside_files(tmp_path):
    (tmp_path / ".env").write_text("API_KEY=abc", encoding="utf-8")
    for path in (".env", "missing.py", "../fuera.py"):
        result = review_code(path, workspace_root=str(tmp_path))
        assert "No se pudo revisar" in result


def test_review_code_caps_findings(monkeypatch, tmp_path):
    (tmp_path / "many.py").write_text("print('hola')\n", encoding="utf-8")
    findings = [
        {"severity": "low", "line": index, "message": f"H {index}"} for index in range(8)
    ]

    class FakeClient:
        def chat_completion(self, messages, model):
            return _response(json.dumps({"findings": findings}))

    result = json.loads(review_code("many.py", workspace_root=str(tmp_path), client=FakeClient()))
    assert len(result["findings"]) == 5


def test_tool_is_registered_and_emits_event(monkeypatch):
    payload = {"path": "sample.py", "findings": [], "summary": "0 hallazgos"}
    monkeypatch.setattr(
        ai_tools,
        "run_code_review",
        lambda path, focus, workspace_root: json.dumps(payload),
    )
    registry = ToolRegistry(subscribe_to_events=False)
    seen = []

    def listener(data):
        seen.append(data)

    event_bus.subscribe(Events.CODE_REVIEWED, listener)
    try:
        names = [schema["function"]["name"] for schema in registry.get_tool_schemas()]
        assert names.count("code_review") == 1
        assert json.loads(registry.code_review("sample.py")) == payload
    finally:
        event_bus.unsubscribe(Events.CODE_REVIEWED, listener)
        registry.dispose()

    assert seen == [{"path": "sample.py", "findings": 0}]
