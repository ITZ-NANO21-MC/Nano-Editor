"""Proveedor estático de palabras clave por lenguaje (T-100).

Complementa a Jedi (solo Python) y a la biblioteca de snippets. No tiene
procesos ni red: solo lee ``completion_providers/keywords.json``.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable

_KEYWORDS_FILE = Path(__file__).resolve().parent.parent / "completion_providers" / "keywords.json"

_LANGUAGE_ALIASES = {
    "javascript": ("javascript", "js"),
    "typescript": ("typescript", "ts"),
    "python": ("python", "py"),
    "cpp": ("cpp", "c++"),
    "c": ("c",),
    "go": ("go", "golang"),
    "rust": ("rust", "rs"),
    "java": ("java",),
    "html": ("html",),
    "css": ("css",),
}


@lru_cache(maxsize=1)
def _catalog() -> dict[str, list[str]]:
    try:
        data = json.loads(_KEYWORDS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {
        str(k): list(dict.fromkeys(str(v) for v in values))
        for k, values in data.items() if isinstance(values, list)
    }


def keywords_for(language: str) -> list[str]:
    """Palabras clave del lenguaje, con alias comunes (`js`, `py`, …)."""
    catalog = _catalog()
    wanted = str(language or "").lower()
    for name, aliases in _LANGUAGE_ALIASES.items():
        if wanted == name or wanted in aliases:
            return list(catalog.get(name, []))
    return list(catalog.get(wanted, []))


def keyword_suggestions(
    language: str, prefix: str = "", limit: int = 30
) -> list[SimpleNamespace]:
    """Sugerencias que empiezan por ``prefix``, como objetos con ``.name``."""
    prefix = (prefix or "").lower()
    result: list[SimpleNamespace] = []
    for word in keywords_for(language):
        if word.lower().startswith(prefix):
            result.append(SimpleNamespace(name=word))
        if len(result) >= limit:
            break
    return result


def merge_unique(*groups: Iterable[SimpleNamespace]) -> list[SimpleNamespace]:
    """Unir sugerencias respetando el orden y sin repetir nombres."""
    seen: set[str] = set()
    merged: list[SimpleNamespace] = []
    for group in groups:
        for item in group:
            name = getattr(item, "name", "")
            if name and name not in seen:
                seen.add(name)
                merged.append(item)
    return merged
