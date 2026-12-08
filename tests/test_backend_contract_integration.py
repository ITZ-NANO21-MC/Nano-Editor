"""Tests de contrato e integración de backends y catálogos (T-056)."""
import inspect
import json
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import pytest

import ai.backend as backend_module
import ai.model_catalog as model_catalog
from ai.backend import Backend, available_backends, get_backend, reset_backends
from ai.client import AIClient
from ai.opencode_backend import OpenCodeBackend
from ai.opencode_catalog import OpenCodeItem, build_prompt_prefix
from config import config

_CONTRACT = {
    "generate_content": {"prompt", "model", "tools", "callback"},
    "chat_completion": {"messages", "model", "tools", "stream"},
    "stream_chat_completion": {"messages", "model", "tools", "on_delta"},
    "stream_content": {"prompt", "model"},
}


@pytest.fixture(autouse=True)
def _clean():
    reset_backends()
    yield
    config.set("AI_BACKEND", "litellm")
    config.set("GROQ_API_KEY", "")
    reset_backends()


def test_registered_backends_satisfy_contract():
    for name in available_backends():
        backend = get_backend(name)
        assert isinstance(backend, Backend)
        assert backend.name == name
        for method, required in _CONTRACT.items():
            parameters = set(inspect.signature(getattr(backend, method)).parameters)
            assert required <= parameters, f"{name}.{method}"


def test_litellm_backend_contract(monkeypatch):
    response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="hola", tool_calls=None)
            )
        ]
    )
    chunks = [
        SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="hola ", tool_calls=None))]),
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    delta=SimpleNamespace(
                        content="mundo",
                        tool_calls=[
                            SimpleNamespace(
                                index=0,
                                id="call_1",
                                function=SimpleNamespace(name="fs_read_file", arguments='{"path":"a.py"}'),
                            )
                        ],
                    )
                )
            ]
        ),
    ]

    def fake_completion(**kwargs):
        return iter(chunks) if kwargs.get("stream") else response

    monkeypatch.setattr(backend_module.litellm, "completion", fake_completion)
    backend = get_backend("litellm")
    captured = []
    assert backend.generate_content("hola", "test/model", callback=lambda content, calls: captured.append(content)) == "hola"
    assert captured == ["hola"]
    assert backend.chat_completion([], "test/model").choices[0].message.content == "hola"

    deltas = []
    streamed = backend.stream_chat_completion([], "test/model", on_delta=deltas.append)
    message = streamed.choices[0].message
    assert message.content == "hola mundo"
    assert deltas == ["hola ", "mundo"]
    assert message.tool_calls[0].function.name == "fs_read_file"
    assert json.loads(message.tool_calls[0].function.arguments) == {"path": "a.py"}


class _Stdout:
    def __init__(self):
        self.lines = deque()

    def push(self, payload):
        self.lines.append(json.dumps(payload, ensure_ascii=False) + "\n")

    def readline(self):
        return self.lines.popleft() if self.lines else ""


class _Stdin:
    def __init__(self, owner):
        self.owner = owner

    def write(self, line):
        self.owner.on_write(json.loads(line))

    def flush(self):
        pass


class FakeProcess:
    def __init__(self):
        self.stdin = _Stdin(self)
        self.stdout = _Stdout()
        self.stderr = iter(())

    def on_write(self, message):
        if "method" not in message:
            return
        request_id = message.get("id")
        if message["method"] == "initialize":
            self.stdout.push(
                {"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": 1, "agentCapabilities": {}}}
            )
        elif message["method"] == "session/new":
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"sessionId": "ses_1"}})
        elif message["method"] == "session/prompt":
            for text in ("hola ", "mundo"):
                self.stdout.push(
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "sessionId": "ses_1",
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "content": {"type": "text", "text": text},
                            },
                        },
                    }
                )
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"stopReason": "end_turn"}})

    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 0

    def kill(self):
        pass


def test_opencode_backend_contract(tmp_path, monkeypatch):
    monkeypatch.setattr("ai.opencode_catalog.DEFAULT_BUNDLE_DIR", tmp_path / "empty")
    monkeypatch.setattr(
        "ai.opencode_catalog.os.path.expanduser",
        lambda value: str(tmp_path / "home") if value == "~" else value,
    )
    config.set("AI_SKILLS_AUTO", "false")
    process = FakeProcess()
    backend = OpenCodeBackend(
        workspace_root=str(tmp_path),
        popen_factory=lambda *args, **options: process,
    )

    assert backend.generate_content("hola", "test/model") == "hola mundo"
    assert backend.chat_completion([{"role": "user", "content": "hola"}], "test/model").choices[0].message.content == "hola mundo"
    deltas = []
    streamed = backend.stream_chat_completion([], "test/model", on_delta=deltas.append)
    assert streamed.choices[0].message.content == "hola mundo"
    assert deltas == ["hola ", "mundo"]
    assert list(backend.stream_content("hola", "test/model")) == ["hola ", "mundo"]
    config.set("AI_SKILLS_AUTO", "true")


def test_model_catalog_contract_and_groq_key():
    config.set("GROQ_API_KEY", "test-key")
    try:
        assert model_catalog.api_key_env("Groq") == "GROQ_API_KEY"
        for provider in model_catalog.providers():
            models = model_catalog.local_models(provider, limit=3)
            assert models, provider
            assert len(models) <= 3
            assert all("/" in model for model in models)
        models, source = model_catalog.catalog_for("Groq", opener=lambda *a, **k: None)
        assert source == "local"
        assert models
    finally:
        config.set("GROQ_API_KEY", "")


def test_catalog_prompt_prefix_contract():
    items = [
        OpenCodeItem("skills", "demo", "Demo", Path("/tmp/demo.md"), "workspace", True),
        OpenCodeItem("commands", "build", "Build", Path("/tmp/build.md"), "workspace", False),
    ]
    assert build_prompt_prefix(items) == "/demo\n"
    assert build_prompt_prefix([]) == ""


def test_client_contract_after_backend_change(monkeypatch):
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok", tool_calls=None))]
    )
    monkeypatch.setattr(
        backend_module.litellm,
        "completion",
        lambda **kwargs: iter([]) if kwargs.get("stream") else response,
    )
    client = AIClient()

    assert client.generate_content("hola", "test/model") == "ok"
    assert client.chat_completion([], "test/model").choices[0].message.content == "ok"
    client.use_backend("litellm")
    assert client.generate_content("hola", "test/model") == "ok"
    assert list(client.stream_content("hola", "test/model")) == []
