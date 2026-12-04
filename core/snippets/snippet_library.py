"""Biblioteca de snippets por lenguaje."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Optional

from logger import logger

from core.snippets.snippet_manager import Snippet, SnippetManager

LIBRARY_DIR = Path(__file__).parent / "library"

EXTENSION_TO_LANGUAGE = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".go": "go",
    ".rs": "rust",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
}


def language_from_path(file_path: Optional[str]) -> Optional[str]:
    if not file_path:
        return None
    return EXTENSION_TO_LANGUAGE.get(Path(file_path).suffix.lower())


def load_snippet_file(
    path: str | Path,
    language: Optional[str] = None,
) -> list[Snippet]:
    source = Path(path)
    with source.open(encoding="utf-8") as handle:
        payload = json.load(handle)

    if not isinstance(payload, dict):
        raise ValueError("La biblioteca de snippets debe ser un objeto JSON")

    declared_language = payload.get("language")
    raw = payload.get("snippets")
    if raw is None:
        raw = {
            key: value
            for key, value in payload.items()
            if key not in ("language", "name")
        }
    if not isinstance(raw, dict):
        raise ValueError("'snippets' debe ser un objeto JSON")

    default_language = language or declared_language or source.stem
    snippets: list[Snippet] = []

    for prefix, entry in raw.items():
        if not isinstance(prefix, str) or not prefix.strip():
            logger.warning(f"Snippet ignorado por prefijo inválido en {source}")
            continue

        body = ""
        description = ""
        item_language = None
        if isinstance(entry, str):
            body = entry
        elif isinstance(entry, dict):
            body = entry.get("body", "")
            description = entry.get("description", "")
            item_language = entry.get("language")
        else:
            logger.warning(f"Snippet '{prefix}' ignorado por formato inválido en {source}")
            continue

        if not isinstance(body, str) or not body.strip():
            logger.warning(f"Snippet '{prefix}' ignorado por cuerpo vacío en {source}")
            continue

        snippets.append(
            Snippet(
                prefix=prefix,
                body=body,
                description=str(description),
                language=str(item_language or default_language),
            )
        )

    return snippets


def load_builtin_library(
    language: Optional[str] = None,
) -> dict[str, list[Snippet]]:
    if language:
        source = LIBRARY_DIR / f"{language}.json"
        if not source.exists():
            return {}
        return {language: load_snippet_file(source, language)}

    libraries: dict[str, list[Snippet]] = {}
    for source in sorted(LIBRARY_DIR.glob("*.json")):
        libraries[source.stem] = load_snippet_file(source, source.stem)
    return libraries


def install_builtin_snippets(
    manager: SnippetManager,
    languages: Optional[Iterable[str]] = None,
) -> int:
    libraries = load_builtin_library()
    if languages is not None:
        libraries = {
            language: libraries[language]
            for language in languages
            if language in libraries
        }

    installed = 0
    for snippets in libraries.values():
        for snippet in snippets:
            manager.register(
                snippet.prefix,
                snippet.body,
                snippet.description,
                snippet.language,
            )
            installed += 1
    return installed
