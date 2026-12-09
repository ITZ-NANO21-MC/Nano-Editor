"""Tests de carga y persistencia de snippets de usuario."""
import json

from ai.snippet_import import install_vscode_snippets_from_file
from core.snippets import SnippetManager


def test_load_user_snippets_reads_workspace_library(tmp_path):
    lib = tmp_path / ".nano" / "snippets"
    lib.mkdir(parents=True)
    (lib / "python.json").write_text(
        '{"language":"python","snippets":{"myfor":{"body":"for x in y:\\n    $0"}}}',
        encoding="utf-8",
    )
    manager = SnippetManager()
    assert manager.load_user_snippets(str(tmp_path)) == 1
    assert manager.get("myfor", "python") is not None


def test_load_user_snippets_ignores_invalid_file(tmp_path):
    lib = tmp_path / ".nano" / "snippets"
    lib.mkdir(parents=True)
    (lib / "python.json").write_text("{ invalid json", encoding="utf-8")
    assert SnippetManager().load_user_snippets(str(tmp_path)) == 0


def test_import_from_vscode_persists_snippets(tmp_path):
    source = tmp_path / "code-snippets"
    source.write_text(
        '{\n  // snippet de ejemplo\n'
        '  "Py For":{"prefix":"pyfor","body":"for ${1:i} in ${2:xs}:\\n    $0",'
        '"scope":"python"},\n}',
        encoding="utf-8",
    )
    manager = SnippetManager()
    count = install_vscode_snippets_from_file(str(source), str(tmp_path), manager)
    assert count == 1
    assert manager.get("pyfor", "python") is not None
    assert (tmp_path / ".nano" / "snippets" / "python.json").exists()


def test_import_over_builtin_prefix_is_persisted(tmp_path):
    source = tmp_path / "code-snippets"
    source.write_text(
        '{"For":{"prefix":"for","body":"for ${1:x} in ${2:xs}:\\n    $0",'
        '"scope":"python"}}',
        encoding="utf-8",
    )
    manager = SnippetManager()
    manager.load_builtin()
    assert manager.get("for", "python") is not None

    count = install_vscode_snippets_from_file(str(source), str(tmp_path), manager)
    target = tmp_path / ".nano" / "snippets" / "python.json"
    assert count == 1
    assert target.exists(), "el prefijo importado ya existía y no se persistió"
    persisted = json.loads(target.read_text(encoding="utf-8"))
    assert "for" in persisted["snippets"]
