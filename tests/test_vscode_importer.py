"""Tests del importador de snippets de VSCode (T-024)."""
import pytest

from core.snippets import (
    GLOBAL_SCOPE,
    SnippetManager,
    install_vscode_snippets,
    normalize_scope,
    parse_vscode_snippets,
    strip_jsonc,
)

SAMPLE = """{
  // snippets de ejemplo
  "Print": {
    "prefix": ["log", "print"],
    "body": [
      "console.log('${1:msg}');",
      "$0"
    ],
    "description": "Imprimir",
    "scope": "javascript,typescript",
  },
  "Py For": {
    "prefix": "pyfor",
    "body": "for ${1:i} in ${2:items}:\\n    $0",
    "scope": "py",
    "description": "Bucle for"
  },
  "Todo": {
    "prefix": "todo",
    "body": "TODO: ${1:text}"
  },
  "Bad": 42,
}
"""


def test_strip_jsonc_preserves_urls_and_removes_comments():
    cleaned = strip_jsonc('{"url": "https://x/y", /* note */ "a": 1,}')
    assert "https://x/y" in cleaned
    assert "note" not in cleaned
    assert ",}" not in cleaned


def test_normalize_scope_handles_aliases_and_lists():
    assert normalize_scope("py, js") == ["python", "javascript"]
    assert normalize_scope(["ts", "c++", "plaintext"]) == ["typescript", "cpp", GLOBAL_SCOPE]
    assert normalize_scope(None) == [GLOBAL_SCOPE]


def test_parse_vscode_snippets(tmp_path):
    source = tmp_path / "example.code-snippets"
    source.write_text(SAMPLE, encoding="utf-8")

    snippets = parse_vscode_snippets(source)
    by_key = {(snippet.prefix, snippet.language): snippet for snippet in snippets}

    assert ("log", "javascript") in by_key
    assert ("log", "typescript") in by_key
    assert by_key[("log", "javascript")].body == "console.log('${1:msg}');\n$0"
    assert by_key[("log", "javascript")].description == "Imprimir"

    assert ("pyfor", "python") in by_key
    assert by_key[("pyfor", "python")].body == "for ${1:i} in ${2:items}:\n    $0"

    assert ("todo", GLOBAL_SCOPE) in by_key
    assert all(snippet.prefix != "Bad" for snippet in snippets)


def test_install_vscode_snippets_registers_by_language(tmp_path):
    source = tmp_path / "example.code-snippets"
    source.write_text(SAMPLE, encoding="utf-8")

    manager = SnippetManager()
    assert install_vscode_snippets(manager, source) == 4
    assert manager.get("log", "javascript") is not None
    assert manager.get("log", "typescript") is not None
    assert manager.get("pyfor", "python") is not None
    assert manager.get("todo", GLOBAL_SCOPE) is not None

    expansion = manager.expand_prefix("log", "javascript", values={1: "hola"})
    assert expansion is not None
    assert expansion.text == "console.log('hola');\n"


def test_manager_import_method_and_invalid_file(tmp_path):
    source = tmp_path / "example.code-snippets"
    source.write_text(SAMPLE, encoding="utf-8")

    manager = SnippetManager()
    assert manager.import_vscode_snippets(str(source)) == 4

    bad = tmp_path / "bad.code-snippets"
    bad.write_text('["not", "an", "object"]', encoding="utf-8")
    with pytest.raises(ValueError):
        parse_vscode_snippets(bad)
