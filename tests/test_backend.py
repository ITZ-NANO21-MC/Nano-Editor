"""Tests del contrato de backends y la factory lazy (T-049)."""
import pytest

from ai.backend import (
    Backend,
    available_backends,
    get_backend,
    register_backend,
    reset_backends,
    unregister_backend,
)
from ai.client import AIClient
from config import config


class FakeBackend(Backend):
    name = "fake"

    def generate_content(self, prompt, model, tools=None, callback=None):
        return f"generate:{prompt}"

    def chat_completion(self, messages, model, tools=None, stream=False):
        return "chat"

    def stream_chat_completion(self, messages, model, tools=None, on_delta=None):
        if on_delta:
            on_delta("x")
        return "stream"

    def stream_content(self, prompt, model):
        yield "a"


@pytest.fixture(autouse=True)
def _clean_backends():
    reset_backends()
    yield
    unregister_backend("fake")
    unregister_backend("dupe")
    config.set("AI_BACKEND", "litellm")
    reset_backends()


def test_factory_is_lazy_and_caches_instance():
    calls = []

    def factory():
        calls.append(1)
        return FakeBackend()

    register_backend("fake", factory)
    assert calls == []

    first = get_backend("fake")
    second = get_backend("fake")
    assert calls == [1]
    assert first is second


def test_unknown_backend_raises():
    with pytest.raises(ValueError, match="backend desconocido"):
        get_backend("no-existe")


def test_duplicate_registration_is_rejected():
    register_backend("fake", FakeBackend)
    with pytest.raises(ValueError, match="ya registrado"):
        register_backend("fake", FakeBackend)
    assert "fake" in available_backends()


def test_ai_client_delegates_to_configured_backend():
    register_backend("fake", FakeBackend)
    config.set("AI_BACKEND", "fake")
    client = AIClient()

    assert isinstance(client.backend, FakeBackend)
    assert client.generate_content("hola", "test/model") == "generate:hola"
    assert client.chat_completion([], "test/model") == "chat"
    deltas = []
    assert client.stream_chat_completion([], "test/model", on_delta=deltas.append) == "stream"
    assert deltas == ["x"]
    assert list(client.stream_content("hola", "test/model")) == ["a"]


def test_ai_client_falls_back_to_litellm():
    config.set("AI_BACKEND", "no-existe")
    client = AIClient()
    assert client.backend.name == "litellm"
