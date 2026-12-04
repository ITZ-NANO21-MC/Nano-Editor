"""Tests del motor de snippets (T-021)."""
from core.snippets import (
    Snippet,
    SnippetManager,
    expand_snippet,
    parse_snippet,
)


def test_parse_simple_tabstops():
    tokens = parse_snippet("def $1(a, $2):\n    $0")
    assert [(token.kind, token.index) for token in tokens] == [
        ("text", -1),
        ("tabstop", 1),
        ("text", -1),
        ("tabstop", 2),
        ("text", -1),
        ("final", -1),
    ]


def test_expand_uses_default_values_and_spans():
    expansion = expand_snippet("for ${1:i} in ${2:items}:\n    $0")
    assert expansion.text == "for i in items:\n    "
    assert expansion.tabstops[1][0].start == 4
    assert expansion.tabstops[1][0].end == 5
    assert expansion.tabstops[2][0].start == 9
    assert expansion.tabstops[2][0].end == 14
    assert expansion.final_cursor == len(expansion.text)


def test_expand_uses_supplied_values():
    expansion = expand_snippet(
        "for ${1:i} in ${2:items}:\n    $0",
        values={1: "idx", 2: "range(10)"},
    )
    assert expansion.text == "for idx in range(10):\n    "
    assert expansion.tabstops[1][0].start == 4
    assert expansion.tabstops[1][0].end == 7
    assert expansion.tabstops[2][0].start == 11
    assert expansion.tabstops[2][0].end == 20


def test_repeated_tabstop_mirrors_value():
    expansion = expand_snippet("${1:name} = $1", values={1: "user"})
    assert expansion.text == "user = user"
    assert len(expansion.tabstops[1]) == 2
    first, second = expansion.tabstops[1]
    assert expansion.text[first.start:first.end] == "user"
    assert expansion.text[second.start:second.end] == "user"


def test_escaped_dollar_is_literal():
    expansion = expand_snippet("price = \\$5 and $1", values={1: "total"})
    assert expansion.text == "price = $5 and total"


def test_unclosed_placeholder_remains_literal():
    expansion = expand_snippet("cost ${1")
    assert expansion.text == "cost ${1"
    assert expansion.tabstops == {}


def test_nested_placeholder_default_is_preserved():
    expansion = expand_snippet("value = ${1:foo ${2:bar}}")
    assert expansion.text == "value = foo ${2:bar}"
    assert expansion.tabstops[1][0].end - expansion.tabstops[1][0].start == len("foo ${2:bar}")


def test_manager_register_and_expand_prefix():
    manager = SnippetManager()
    snippet = manager.register(
        "for",
        "for ${1:i} in ${2:items}:\n    $0",
        description="for loop",
    )
    assert isinstance(snippet, Snippet)
    assert manager.get("for") == snippet
    assert [item.prefix for item in manager.all("python")] == ["for"]

    expansion = manager.expand_prefix("for", values={1: "x"})
    assert expansion is not None
    assert expansion.text == "for x in items:\n    "
    assert manager.expand_prefix("missing") is None

    assert manager.unregister("for") is True
    assert manager.get("for") is None
