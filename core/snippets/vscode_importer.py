"""Importador de snippets `.code-snippets` de VSCode."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from logger import logger

from core.snippets.snippet_manager import Snippet, SnippetManager

GLOBAL_SCOPE = "global"

SCOPE_ALIASES = {
    "py": "python",
    "js": "javascript",
    "jsx": "javascript",
    "javascriptreact": "javascript",
    "ts": "typescript",
    "tsx": "typescript",
    "typescriptreact": "typescript",
    "c++": "cpp",
    "cc": "cpp",
    "cxx": "cpp",
    "hpp": "cpp",
    "cs": "csharp",
    "csharp": "csharp",
    "htm": "html",
    "plaintext": GLOBAL_SCOPE,
}


def strip_jsonc(text: str) -> str:
    output: list[str] = []
    index = 0
    in_string = False
    escaped = False

    while index < len(text):
        char = text[index]
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue

        if char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue

        if char == "/" and index + 1 < len(text) and text[index + 1] == "/":
            while index < len(text) and text[index] not in "\r\n":
                index += 1
            continue

        if char == "/" and index + 1 < len(text) and text[index + 1] == "*":
            index += 2
            while index + 1 < len(text) and not (text[index] == "*" and text[index + 1] == "/"):
                if text[index] in "\r\n":
                    output.append(text[index])
                index += 1
            index = min(index + 2, len(text))
            continue

        if char == ",":
            following = index + 1
            while following < len(text) and text[following].isspace():
                following += 1
            if following < len(text) and text[following] in "}]":
                index += 1
                continue

        output.append(char)
        index += 1

    return "".join(output)


def normalize_scope(scope: object) -> list[str]:
    if isinstance(scope, str):
        parts = scope.split(",")
    elif isinstance(scope, (list, tuple)):
        parts = [str(part) for part in scope]
    else:
        return [GLOBAL_SCOPE]

    languages: list[str] = []
    for part in parts:
        name = part.strip().lower()
        if not name:
            continue
        name = SCOPE_ALIASES.get(name, name)
        if name not in languages:
            languages.append(name)
    return languages or [GLOBAL_SCOPE]


def _body_to_text(body: object) -> Optional[str]:
    if isinstance(body, str):
        return body
    if isinstance(body, (list, tuple)) and all(isinstance(line, str) for line in body):
        return "\n".join(body)
    return None


def _description_to_text(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return " ".join(str(part) for part in value)
    return "" if value is None else str(value)


def _prefix_to_text(value: object, fallback: str) -> str:
    if isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, str) and item.strip():
                return item
        return fallback
    if isinstance(value, str) and value.strip():
        return value
    return fallback


def parse_vscode_snippets(path: str | Path) -> list[Snippet]:
    source = Path(path)
    text = source.read_text(encoding="utf-8")
    payload = json.loads(strip_jsonc(text))

    if not isinstance(payload, dict):
        raise ValueError("El fichero .code-snippets debe contener un objeto JSON")

    global_scopes = normalize_scope(payload.get("scope")) if "scope" in payload else [GLOBAL_SCOPE]
    snippets: list[Snippet] = []

    for name, entry in payload.items():
        if not isinstance(entry, dict):
            logger.warning(f"Snippet VSCode '{name}' ignorado por formato inválido en {source}")
            continue

        body = _body_to_text(entry.get("body"))
        if not body or not body.strip():
            logger.warning(f"Snippet VSCode '{name}' ignorado por cuerpo vacío en {source}")
            continue

        prefix = _prefix_to_text(entry.get("prefix"), str(name))
        description = _description_to_text(
            entry.get("description") or entry.get("documentation") or ""
        )
        scopes = normalize_scope(entry["scope"]) if "scope" in entry else global_scopes

        for language in scopes:
            snippets.append(
                Snippet(
                    prefix=prefix,
                    body=body,
                    description=description,
                    language=language,
                )
            )

    return snippets


def install_vscode_snippets(manager: SnippetManager, path: str | Path) -> int:
    snippets = parse_vscode_snippets(path)
    for snippet in snippets:
        manager.register(
            snippet.prefix,
            snippet.body,
            snippet.description,
            snippet.language,
        )
    return len(snippets)
