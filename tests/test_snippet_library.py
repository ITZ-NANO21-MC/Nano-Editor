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


ALL_LANGUAGES = {
    "python", "javascript", "typescript", "java", "cpp", "c", "go", "rust",
    "html", "css", "bash", "sql", "json", "markdown", "yaml", "php",
    "csharp", "kotlin", "swift", "ruby", "lua", "jsx", "vue", "dockerfile",
    "gitignore",
}


def test_language_from_path():
    assert language_from_path("main.py") == "python"
    assert language_from_path("index.ts") == "typescript"
    assert language_from_path("lib.rs") == "rust"
    assert language_from_path("style.css") == "css"
    assert language_from_path("script.sh") == "bash"
    assert language_from_path("data.sql") == "sql"
    assert language_from_path("README.md") == "markdown"
    assert language_from_path("config.yaml") == "yaml"
    assert language_from_path("App.cs") == "csharp"
    assert language_from_path("Main.kt") == "kotlin"
    assert language_from_path("App.swift") == "swift"
    assert language_from_path("Component.tsx") == "jsx"
    assert language_from_path("Widget.jsx") == "jsx"
    assert language_from_path("App.vue") == "vue"
    assert language_from_path("Dockerfile") == "dockerfile"
    assert language_from_path("Dockerfile.dev") == "dockerfile"
    assert language_from_path(".gitignore") == "gitignore"
    assert language_from_path("notes.txt") is None
    assert language_from_path(None) is None


def test_builtin_library_covers_languages():
    libraries = load_builtin_library()
    assert ALL_LANGUAGES <= set(libraries)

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
    assert count >= 8
    assert {"def", "class", "for", "main"} <= {s.prefix for s in manager.all("python")}
    assert {"fn", "arrow", "for", "log"} <= {s.prefix for s in manager.all("javascript")}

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


def test_prefix_field_takes_priority_over_key(tmp_path):
    source = tmp_path / "aliases.json"
    source.write_text(
        json.dumps({
            "language": "python",
            "snippets": {
                "long_key": {"prefix": "short", "body": "value = ${1:x}"},
                "plain": {"body": "other"},
            },
        }),
        encoding="utf-8",
    )
    snippets = {snippet.prefix for snippet in load_snippet_file(source)}
    assert snippets == {"short", "plain"}


def test_invalid_declared_prefix_is_ignored(tmp_path):
    source = tmp_path / "bad_prefix.json"
    source.write_text(
        json.dumps({
            "snippets": {
                "valid": {"prefix": "ok", "body": "x"},
                "blank": {"prefix": "   ", "body": "y"},
            },
        }),
        encoding="utf-8",
    )
    assert [snippet.prefix for snippet in load_snippet_file(source)] == ["ok"]


def test_load_snippet_file_rejects_invalid_root(tmp_path):
    source = tmp_path / "bad.json"
    source.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    with pytest.raises(ValueError):
        load_snippet_file(source)


def test_manager_load_builtin_and_library(tmp_path):
    manager = SnippetManager()
    assert manager.load_builtin(["python"]) >= 4

    source = tmp_path / "extra.json"
    source.write_text(json.dumps({"extra": "value = ${1:x}"}), encoding="utf-8")
    assert manager.load_library(str(source), "python") == 1
    assert manager.get("extra", "python") is not None
