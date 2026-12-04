"""Tests de integración del subsistema de snippets (T-027)."""
from core.snippets import (
    GLOBAL_SCOPE,
    SnippetManager,
    build_snippet_context,
    expand_snippet,
    language_from_path,
)


def test_builtin_plus_vscode_end_to_end(tmp_path):
    manager = SnippetManager()
    manager.load_builtin(["python"])

    source = tmp_path / "custom.code-snippets"
    source.write_text(
        """{
          // snippet del proyecto
          "Service": {
            "prefix": "svc",
            "scope": "py",
            "body": "class ${1:Name} in ${TM_FILENAME}:\\n    $0",
            "description": "Clase con archivo",
          },
        }
        """,
        encoding="utf-8",
    )
    assert manager.import_vscode_snippets(str(source)) == 1

    context = build_snippet_context(
        "models.py",
        "class Service:\n    pass\n",
        cursor_line=2,
    )
    expansion = manager.expand_prefix(
        "svc",
        "python",
        values={1: "Repo"},
        variables=context,
    )

    assert expansion is not None
    assert expansion.text == "class Repo in models.py:\n    "
    assert expansion.tabstops[1][0].start == 6
    assert expansion.tabstops[1][0].end == 10
    assert expansion.final_cursor == len(expansion.text)


def test_language_resolution_filters_builtin_library():
    manager = SnippetManager()
    manager.load_builtin(["typescript"])

    assert language_from_path("app.ts") == "typescript"
    assert manager.get("interface", "typescript") is not None
    assert manager.get("interface", "python") is None
    assert {item.prefix for item in manager.all("typescript")} == {
        "interface", "type", "fn", "enum",
    }


def test_global_scope_from_vscode_is_reachable(tmp_path):
    source = tmp_path / "global.code-snippets"
    source.write_text(
        '{"Todo": {"prefix": "todo", "body": "TODO: ${1:text}"}}',
        encoding="utf-8",
    )

    manager = SnippetManager()
    manager.import_vscode_snippets(str(source))

    expansion = manager.expand_prefix("todo", GLOBAL_SCOPE, values={1: "fix bug"})
    assert expansion is not None
    assert expansion.text == "TODO: fix bug"


def test_mixed_variables_tabstops_and_escapes():
    context = build_snippet_context("api.py", "class User:\n    pass\n", cursor_line=2)
    expansion = expand_snippet(
        "${TM_FILENAME}: ${TM_CLASS} -> ${1:name} ($1) \\$literal $0",
        values={1: "value"},
        variables=context,
    )

    assert expansion.text == "api.py: User -> value (value) $literal "
    assert len(expansion.tabstops[1]) == 2
    assert expansion.final_cursor == len(expansion.text)


def test_invalid_snippet_entries_do_not_break_import(tmp_path):
    source = tmp_path / "mixed.code-snippets"
    source.write_text(
        """{
          "Good": {"prefix": "ok", "scope": "py", "body": "return ${1:value}"},
          "Bad": 42,
          "Empty": {"prefix": "empty", "body": ""},
        }
        """,
        encoding="utf-8",
    )

    manager = SnippetManager()
    assert manager.import_vscode_snippets(str(source)) == 1
    assert manager.get("ok", "python") is not None
    assert manager.get("empty", "python") is None
