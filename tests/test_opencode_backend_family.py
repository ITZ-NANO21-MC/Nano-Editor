"""Tests de la familia de backends OpenCode y su catálogo."""
from ai.backend import is_opencode_backend


def test_opencode_family_detection():
    assert is_opencode_backend("opencode") is True
    assert is_opencode_backend("opencode-cli") is True
    assert is_opencode_backend("opencode-sdk") is True
    assert is_opencode_backend("litellm") is False


def test_console_request_sends_user_agent(monkeypatch):
    import ai.opencode_models as models

    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"data": [{"id": "hy4-flash-free"}]}'

    def fake_urlopen(request, timeout=None):
        captured["request"] = request
        return Response()

    monkeypatch.setattr(models.urllib_request, "urlopen", fake_urlopen)
    result = models._console_models()
    assert "opencode/hy4-flash-free" in result["opencode"]
    assert captured["request"].headers.get("User-agent") == "NanoEditor/4.0"
