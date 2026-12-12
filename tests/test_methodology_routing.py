"""Tests de metodología según el backend activo."""
import ai.agent as agent_module


def _patch_backend(monkeypatch, name):
    monkeypatch.setattr(
        agent_module.config, "get",
        lambda key, default=None: name if key == "AI_BACKEND" else default,
    )
    monkeypatch.setattr(
        agent_module.config, "get_bool",
        lambda key, default=False: True,
    )


def test_opencode_does_not_inject_sdd_bundle(monkeypatch):
    _patch_backend(monkeypatch, "opencode")
    calls = []

    def boom(*args, **kwargs):
        calls.append(args)
        return ("context", [])

    monkeypatch.setattr(agent_module, "build_methodology_context", boom)
    context, skills = agent_module._methodology_for_backend("/tmp", "goal")
    assert context == "" and skills == []
    assert calls == []


def test_litellm_injects_sdd_bundle(monkeypatch):
    _patch_backend(monkeypatch, "litellm")
    monkeypatch.setattr(
        agent_module, "build_methodology_context",
        lambda *args, **kwargs: ("context", ["skill"]),
    )
    context, skills = agent_module._methodology_for_backend("/tmp", "goal")
    assert context == "context"
    assert skills == ["skill"]
