"""Tests de variables contextuales de snippets (T-023)."""
from core.snippets import (
    SnippetManager,
    build_snippet_context,
    expand_snippet,
    parse_snippet,
)


def test_build_context_python_scope():
    code = (
        "class Service:\n"
        "    def run(self):\n"
        "        value = 1\n"
        "\n"
        "\n"
        "def helper():\n"
        "    pass\n"
    )
    context = build_snippet_context("/workspace/api.py", code, cursor_line=3)
    assert context["TM_FILENAME"] == "api.py"
    assert context["TM_FILENAME_BASE"] == "api"
    assert context["TM_EXTENSION"] == "py"
    assert context["TM_DIRECTORY"] == "/workspace"
    assert context["TM_FILEPATH"] == "/workspace/api.py"
    assert context["TM_CURRENT_LINE"] == "        value = 1"
    assert context["TM_LINE_NUMBER"] == "3"
    assert context["TM_CLASS"] == "Service"
    assert context["TM_FUNCTION"] == "run"

    outside = build_snippet_context("/workspace/api.py", code, cursor_line=7)
    assert outside["TM_CLASS"] == ""
    assert outside["TM_FUNCTION"] == "helper"


def test_build_context_generic_scope():
    code = (
        "class Widget {\n"
        "  function render() {\n"
        "    return 1\n"
        "  }\n"
        "}\n"
    )
    context = build_snippet_context("widget.js", code, cursor_line=2, selected_text="item")
    assert context["TM_CLASS"] == "Widget"
    assert context["TM_FUNCTION"] == "render"
    assert context["TM_SELECTED_TEXT"] == "item"
    assert context["TM_EXTENSION"] == "js"


def test_parse_variable_tokens():
    tokens = parse_snippet("$TM_FILENAME ${TM_CLASS:Default}")
    variables = [token for token in tokens if token.kind == "variable"]
    assert [token.text for token in variables] == ["TM_FILENAME", "TM_CLASS"]
    assert variables[1].default == "Default"


def test_expand_with_variables():
    context = {"TM_FILENAME": "api.py", "TM_CLASS": "Service"}
    expansion = expand_snippet(
        "${TM_FILENAME} ${TM_FUNCTION:main} $TM_CLASS",
        variables=context,
    )
    assert expansion.text == "api.py main Service"
    assert expansion.tabstops == {}


def test_variable_defaults_and_missing_values():
    assert expand_snippet("${UNKNOWN:fallback}", variables={}).text == "fallback"
    assert expand_snippet("${UNKNOWN}", variables={}).text == ""
    assert expand_snippet("${UNKNOWN}", variables=None).text == "${UNKNOWN}"


def test_manager_expand_prefix_with_variables():
    manager = SnippetManager()
    manager.register(
        "meta",
        "file ${TM_FILENAME} in ${TM_CLASS}",
        language="python",
    )
    context = build_snippet_context("models.py", "class User:\n    pass\n", cursor_line=2)
    expansion = manager.expand_prefix("meta", "python", variables=context)
    assert expansion is not None
    assert expansion.text == "file models.py in User"


def test_context_without_file():
    context = build_snippet_context(code="x = 1", cursor_line=1)
    assert "TM_FILENAME" not in context
    assert context["TM_CURRENT_LINE"] == "x = 1"
    assert context["TM_CLASS"] == ""
    assert context["TM_FUNCTION"] == ""
