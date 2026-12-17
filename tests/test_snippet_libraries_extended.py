"""Cobertura de las 25 bibliotecas integradas y sus prefijos declarados."""
import json
from pathlib import Path

import pytest

from core.snippets.snippet_library import LIBRARY_DIR, load_snippet_file
from core.snippets.snippet_manager import expand_snippet

EXPECTED = {
    "python": 17, "javascript": 21, "typescript": 20, "java": 17,
    "c": 16, "cpp": 16, "go": 16, "rust": 17, "html": 18, "css": 13,
    "bash": 14, "sql": 12, "json": 10, "markdown": 16, "yaml": 10,
    "php": 16, "csharp": 16, "kotlin": 14, "swift": 14, "ruby": 13,
    "lua": 12, "jsx": 14, "vue": 14, "dockerfile": 14, "gitignore": 10,
}

# Clave → prefijo declarado en las bibliotecas preexistentes.
LEGACY_ALIASES = {
    "python": {"types": "deft", "listcomp": "lcomp", "dictcomp": "dcomp"},
    "c": {"do_while": "dowhile"},
    "cpp": {"range_for": "forr"},
    "go": {"range": "forr"},
}


@pytest.mark.parametrize("language,count", sorted(EXPECTED.items()))
def test_library_is_valid_and_expands(language, count):
    source = LIBRARY_DIR / f"{language}.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    assert data["language"] == language
    assert len(data["snippets"]) >= count

    snippets = load_snippet_file(source, language)
    assert len(snippets) >= count
    for snippet in snippets:
        assert snippet.language == language
        assert snippet.body.strip()
        expansion = expand_snippet(snippet)
        assert "${" not in expansion.text, f"{language}/{snippet.prefix}"


@pytest.mark.parametrize("language,aliases", LEGACY_ALIASES.items())
def test_legacy_prefix_aliases_are_registered(language, aliases):
    prefixes = {s.prefix for s in load_snippet_file(LIBRARY_DIR / f"{language}.json")}
    assert set(aliases.values()) <= prefixes
    assert not (set(aliases) & prefixes), "la clave antigua no debe seguir activa"


def test_csharp_async_has_no_nested_placeholder():
    body = json.loads((LIBRARY_DIR / "csharp.json").read_text(encoding="utf-8"))[
        "snippets"
    ]["async"]["body"]
    assert "${" not in expand_snippet(body).text
    assert "Task<TResult>" in expand_snippet(body).text
