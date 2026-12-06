"""Tests de búsqueda web con Tavily (T-037)."""
import json
from urllib.error import HTTPError

import ai.tools as ai_tools
import ai.web_search as web_search
from ai.tools import ToolRegistry


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _patch_key(monkeypatch, value="tavily-test"):
    monkeypatch.setattr(
        web_search.config,
        "get",
        lambda key, default=None: value if key == "SEARCH_API_KEY" else default,
    )


def test_search_web_normalizes_and_sends_minimal_payload(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["data"] = json.loads(request.data)
        captured["timeout"] = timeout
        return FakeResponse(
            {
                "answer": "Resumen",
                "results": [
                    {
                        "title": "Python docs",
                        "url": "https://docs.python.org/3/library/asyncio.html",
                        "content": "x" * 900,
                        "score": 0.91,
                    }
                ],
            }
        )

    _patch_key(monkeypatch)
    monkeypatch.setattr(web_search.urllib_request, "urlopen", fake_urlopen)

    result = json.loads(web_search.search_web("python asyncio", 2))

    assert result["query"] == "python asyncio"
    assert result["answer"] == "Resumen"
    assert len(result["results"]) == 1
    assert result["results"][0]["url"].startswith("https://")
    assert len(result["results"][0]["content"]) == 600
    assert captured["url"] == web_search.TAVILY_SEARCH_URL
    assert captured["data"] == {
        "api_key": "tavily-test",
        "query": "python asyncio",
        "search_depth": "basic",
        "max_results": 2,
    }
    assert "workspace" not in captured["data"]
    assert "context" not in captured["data"]


def test_search_web_requires_key(monkeypatch):
    _patch_key(monkeypatch, None)
    result = web_search.search_web("algo")
    assert "SEARCH_API_KEY" in result


def test_search_web_validates_input(monkeypatch):
    _patch_key(monkeypatch)
    assert "consulta" in web_search.search_web("")
    assert "max_results" in web_search.search_web("algo", "bad")


def test_search_web_filters_unsafe_urls(monkeypatch):
    _patch_key(monkeypatch)
    monkeypatch.setattr(
        web_search.urllib_request,
        "urlopen",
        lambda request, timeout=None: FakeResponse(
            {
                "results": [
                    {"title": "bad", "url": "javascript:alert(1)", "content": "x"},
                    {"title": "ok", "url": "https://example.com/doc", "content": "y"},
                ]
            }
        ),
    )

    result = json.loads(web_search.search_web("docs"))
    assert [item["url"] for item in result["results"]] == ["https://example.com/doc"]


def test_search_web_handles_http_errors(monkeypatch):
    _patch_key(monkeypatch)
    for code, expected in ((401, "Auth"), (429, "Rate Limit"), (500, "Error HTTP 500")):
        def fake_urlopen(request, timeout=None, status=code):
            raise HTTPError(web_search.TAVILY_SEARCH_URL, status, "error", None, None)

        monkeypatch.setattr(web_search.urllib_request, "urlopen", fake_urlopen)
        result = web_search.search_web("algo")
        assert expected in result


def test_tool_is_registered_and_delegates(monkeypatch):
    monkeypatch.setattr(ai_tools, "run_web_search", lambda query, max_results: "ok")
    registry = ToolRegistry()
    try:
        names = [schema["function"]["name"] for schema in registry.get_tool_schemas()]
        assert names.count("search_web") == 1
        assert registry.search_web("algo") == "ok"
    finally:
        registry.dispose()
