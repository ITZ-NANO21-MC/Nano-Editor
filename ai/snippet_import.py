"""Importación persistente de snippets de VSCode al workspace."""
from ai.snippet_generator import save_snippet
from core.snippets import SnippetManager, install_vscode_snippets


def install_vscode_snippets_from_file(
    path: str,
    workspace_root: str,
    manager: SnippetManager,
) -> int:
    """Importar snippets de VSCode y guardar los nuevos en ``.nano/snippets/``."""
    before = {(snippet.language, snippet.prefix) for snippet in manager.all()}
    count = install_vscode_snippets(manager, str(path))
    for snippet in manager.all():
        if (snippet.language, snippet.prefix) not in before:
            save_snippet(snippet, str(workspace_root))
    return count
