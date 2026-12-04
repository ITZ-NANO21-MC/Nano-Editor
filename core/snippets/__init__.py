"""API pública del motor de snippets."""
from core.snippets.snippet_library import (
    install_builtin_snippets,
    language_from_path,
    load_builtin_library,
    load_snippet_file,
)
from core.snippets.snippet_manager import (
    Snippet,
    SnippetExpansion,
    SnippetManager,
    SnippetToken,
    Span,
    expand_snippet,
    parse_snippet,
)
from core.snippets.snippet_variables import build_snippet_context

__all__ = [
    "Snippet",
    "SnippetExpansion",
    "SnippetManager",
    "SnippetToken",
    "Span",
    "build_snippet_context",
    "expand_snippet",
    "install_builtin_snippets",
    "language_from_path",
    "load_builtin_library",
    "load_snippet_file",
    "parse_snippet",
]
