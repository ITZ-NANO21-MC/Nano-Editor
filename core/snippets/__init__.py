"""API pública del motor de snippets."""
from core.snippets.snippet_manager import (
    Snippet,
    SnippetExpansion,
    SnippetManager,
    SnippetToken,
    Span,
    expand_snippet,
    parse_snippet,
)

__all__ = [
    "Snippet",
    "SnippetExpansion",
    "SnippetManager",
    "SnippetToken",
    "Span",
    "expand_snippet",
    "parse_snippet",
]
