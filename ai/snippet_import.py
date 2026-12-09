"""Importación persistente de snippets de VSCode al workspace."""
from ai.snippet_generator import save_snippet
from core.snippets import (
    SnippetManager,
    install_vscode_snippets,
    parse_vscode_snippets,
)


def install_vscode_snippets_from_file(
    path: str,
    workspace_root: str,
    manager: SnippetManager,
) -> int:
    """Importar snippets de VSCode y guardar los nuevos en ``.nano/snippets/``."""
    parsed = parse_vscode_snippets(str(path))
    count = install_vscode_snippets(manager, str(path))
    # Persistir todo lo parseado: un prefijo que ya existía en memoria (por
    # ejemplo un builtin) debe sobrescribirse también en disco.
    for snippet in parsed:
        save_snippet(snippet, str(workspace_root))
    return count
