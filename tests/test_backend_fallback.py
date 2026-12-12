"""Tests del fallback ACP → CLI → SDK → LiteLLM."""
from types import SimpleNamespace

import ai.client as client_module


class FakeBackend:
    def __init__(self, name, fail=False):
        self.name = name
        self.fail = fail
        self.calls = []

    def generate_content(self, *args, **kwargs):
        self.calls.append(args)
        if self.fail:
            raise RuntimeError("boom")
        return self.name


def test_run_falls_back_through_opencode_chain(monkeypatch):
    acp = FakeBackend("opencode", fail=True)
    cli = FakeBackend("opencode-cli", fail=True)
    sdk = FakeBackend("opencode-sdk", fail=True)
    litellm = FakeBackend("litellm")
    registry = {b.name: b for b in (cli, sdk, litellm)}

    monkeypatch.setattr(client_module, "get_backend", lambda name=None, **k: registry[name])
    client = client_module.AIClient(backend=acp)
    result = client.generate_content("hola", "modelo")

    assert result == "litellm"
    assert cli.calls and sdk.calls and litellm.calls


def test_sdk_backend_uses_injected_module():
    from ai.opencode_sdk_backend import OpenCodeSdkBackend

    class FakeServer:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def client(self):
            return SimpleNamespace(
                session=SimpleNamespace(
                    run=lambda prompt, **kwargs: SimpleNamespace(text=f"sdk:{prompt}")
                )
            )

    fake_module = SimpleNamespace(OpencodeServer=FakeServer)
    backend = OpenCodeSdkBackend(sdk_module=fake_module, model="opencode/hy4-flash-free")
    assert backend.generate_content("hola", "opencode/hy4-flash-free") == "sdk:hola"


def test_run_stops_at_first_working_candidate(monkeypatch):
    acp = FakeBackend("opencode", fail=True)
    cli = FakeBackend("opencode-cli")
    sdk = FakeBackend("opencode-sdk")
    registry = {"opencode-cli": cli, "opencode-sdk": sdk}
    monkeypatch.setattr(client_module, "get_backend", lambda name=None, **k: registry[name])
    client = client_module.AIClient(backend=acp)
    assert client.generate_content("hola", "modelo") == "opencode-cli"
    assert sdk.calls == []
