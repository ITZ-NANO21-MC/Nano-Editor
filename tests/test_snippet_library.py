"""Tests de la biblioteca de snippets por lenguaje (T-022)."""
import json

import pytest

from core.snippets import (
    SnippetManager,
    install_builtin_snippets,
    language_from_path,
    load_builtin_library,
    load_snippet_file,
)


def test_language_from_path():
    assert language_from_path("main.py") == "python"
    assert language_from_path("index.ts") == "typescript"
    assert language_from_path("lib.rs") == "rust"
    assert language_from_path("style.css") == "css"
    assert language_from_path("notes.txt") is None
    assert language_from_path(None) is None


def test_builtin_library_covers_languages():
    libraries = load_builtin_library()
    assert {"python", "javascript", "typescript", "java", "cpp", "c", "go", "rust", "html", "css"} <= set(libraries)

    python = {snippet.prefix: snippet for snippet in libraries["python"]}
    assert "def" in python
    assert "${1:name}" in python["def"].body
    assert python["def"].language == "python"

    for language, snippets in libraries.items():
        assert snippets, language
        for snippet in snippets:
            assert snippet.language == language
            assert snippet.body.strip()


def test_install_builtin_snippets_registers_by_language():
    manager = SnippetManager()
    count = install_builtin_snippets(manager, ["python", "javascript"])
    assert count == 8
    assert {snippet.prefix for snippet in manager.all("python")} == {"def", "class", "for", "main"}
    assert {snippet.prefix for snippet in manager.all("javascript")} == {"fn", "arrow", "for", "log"}

    expansion = manager.expand_prefix("for", "python", values={1: "x"})
    assert expansion is not None
    assert expansion.text == "for x in items:\n    "


def test_load_snippet_file_skips_invalid_entries(tmp_path):
    source = tmp_path / "custom.json"
    source.write_text(
        json.dumps(
            {
                "language": "python",
                "snippets": {
                    "short": "return ${1:value}",
                    "detailed": {
                        "body": "print(${1:value})",
                        "description": "Imprimir",
                    },
                    "bad": 42,
                    "empty": {"body": ""},
                },
            }
        ),
        encoding="utf-8",
    )

    snippets = load_snippet_file(source)
    assert {snippet.prefix for snippet in snippets} == {"short", "detailed"}
    assert all(snippet.language == "python" for snippet in snippets)


def test_load_snippet_file_accepts_explicit_language(tmp_path):
    source = tmp_path / "custom.json"
    source.write_text(json.dumps({"hello": "print('hi')"}), encoding="utf-8")
    snippets = load_snippet_file(source, "python")
    assert snippets[0].language == "python"


def test_load_snippet_file_rejects_invalid_root(tmp_path):
    source = tmp_path / "bad.json"
    source.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    with pytest.raises(ValueError):
        load_snippet_file(source)


def test_manager_load_builtin_and_library(tmp_path):
    manager = SnippetManager()
    assert manager.load_builtin(["python"]) == 4

    source = tmp_path / "extra.json"
    source.write_text(json.dumps({"extra": "value = ${1:x}"}), encoding="utf-8")
    assert manager.load_library(str(source), "python") == 1
    assert manager.get("extra", "python") is not None
