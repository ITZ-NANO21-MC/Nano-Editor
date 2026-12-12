"""Tests del agrupamiento de modelos de OpenCode por familia."""
import io
import json
from types import SimpleNamespace


def _console_payload(ids):
    return io.BytesIO(
        json.dumps({"data": [{"id": i, "owned_by": "opencode"} for i in ids]}).encode()
    )


def test_console_models_are_grouped_by_family(monkeypatch):
    import ai.opencode_models as models

    monkeypatch.setattr(
        models.urllib_request, "urlopen",
        lambda *a, **k: _console_payload(
            ["claude-sonnet-5-5", "gpt-6.2-sol", "hy4-flash-free"]
        ),
    )
    grouped = models._console_models()
    assert "anthropic" in grouped and "openai" in grouped and "opencode" in grouped
    assert grouped["anthropic"] == ["opencode/claude-sonnet-5-5"]
    assert grouped["openai"] == ["opencode/gpt-6.2-sol"]
    assert grouped["opencode"] == ["opencode/hy4-flash-free"]
