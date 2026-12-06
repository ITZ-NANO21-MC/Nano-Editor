"""Tests del tool read_url_content (T-038)."""
import json
from urllib.error import HTTPError

import ai.tools as ai_tools
import ai.url_reader as url_reader
from ai.tools import ToolRegistry


class FakeHeaders:
    def __init__(self, content_type="text/html", charset="utf-8"):
        self.content_type = content_type
        self.charset = charset

    def get_content_type(self):
        return self.content_type

    def get_content_charset(self):
        return self.charset


class FakeResponse:
    def __init__(self, body, content_type="text/html", charset="utf-8"):
        raw = body.encode(charset) if isinstance(body, str) else body
        self._body = raw
        self.headers = FakeHeaders(content_type, charset)

    def read(self, size=-1):
        if size is None or size < 0:
            chunk, self._body = self._body, b""
            return chunk
        chunk, self._body = self._body[:size], self._body[size:]
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _patch_dns(monkeypatch):
    monkeypatch.setattr(
        url_reader.socket,
        "getaddrinfo",
        lambda host, port, type=None: [("x", 0, 0, "", ("93.184.216.34", 0))],
    )


def test_read_url_extracts_visible_text(monkeypatch):
    _patch_dns(monkeypatch)
    html = (
        "<html><head><title>Docs</title><style>x</style></head>"
        "<body><script>alert(1)</script><p>Hola   mundo</p></body></html>"
    )
    monkeypatch.setattr(url_reader, "open_url", lambda request, timeout: FakeResponse(html))

    result = json.loads(url_reader.read_url_content("https://example.com/docs"))

    assert result["title"] == "Docs"
    assert result["text"] == "Hola mundo"
    assert "alert" not in result["text"]
    assert result["url"] == "https://example.com/docs"


def test_read_url_rejects_unsafe_urls(monkeypatch):
    _patch_dns(monkeypatch)
    for bad in (
        "file:///etc/passwd",
        "http://localhost:8000/x",
        "http://169.254.169.254/latest/meta-data",
        "http://user:pass@example.com/",
        "http://example.com:8080/x",
    ):
        assert "URL no permitida" in url_reader.read_url_content(bad)


def test_read_url_rejects_binary_content(monkeypatch):
    _patch_dns(monkeypatch)
    monkeypatch.setattr(
        url_reader,
        "open_url",
        lambda request, timeout: FakeResponse(b"%PDF", content_type="application/pdf"),
    )
    result = url_reader.read_url_content("https://example.com/doc.pdf")
    assert "no soportado" in result
    assert "application/pdf" in result


def test_read_url_enforces_byte_limit(monkeypatch):
    _patch_dns(monkeypatch)
    monkeypatch.setattr(
        url_reader,
        "open_url",
        lambda request, timeout: FakeResponse("x" * (url_reader._MAX_BYTES + 1)),
    )
    result = url_reader.read_url_content("https://example.com/big")
    assert "contenido mayor" in result


def test_read_url_handles_http_errors(monkeypatch):
    _patch_dns(monkeypatch)
    for code, expected in ((404, "HTTP 404"), (403, "HTTP 403"), (500, "Error HTTP 500")):
        def fake_open(request, timeout, status=code):
            raise HTTPError("https://example.com", status, "error", None, None)

        monkeypatch.setattr(url_reader, "open_url", fake_open)
        assert expected in url_reader.read_url_content("https://example.com/x")


def test_tool_is_registered_and_delegates(monkeypatch):
    monkeypatch.setattr(ai_tools, "run_read_url_content", lambda url, max_chars: "ok")
    registry = ToolRegistry()
    try:
        names = [schema["function"]["name"] for schema in registry.get_tool_schemas()]
        assert names.count("read_url_content") == 1
        assert registry.read_url_content("https://example.com") == "ok"
    finally:
        registry.dispose()
