"""Generación de snippets con IA usando contexto mínimo."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from config import config
from core.snippets import Snippet, load_snippet_file
from ai.client import AIClient
from ai.utils import clean_ai_json_response

_PREFIX_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]{0,39}$")
_SECRET_RE = re.compile(r"(api[_ -]?key|token|secret|password)\s*=", re.IGNORECASE)
_MAX_BODY_CHARS = 2000


def build_create_snippet_prompt(language: str, description: str, prefix: str) -> str:
    requested = f" Use the prefix '{prefix}'." if prefix else ""
    return (
        f"Generate one reusable code snippet for {language}.\n"
        f"Goal: {description}.{requested}\n"
        "Return ONLY valid JSON with keys: prefix, body, description.\n"
        "The body may include $1, ${1:default} and $0 placeholders.\n"
        "Do not include explanations, secrets or file paths."
    )


def _parse_response(text: str) -> dict:
    cleaned = clean_ai_json_response(text)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("La respuesta debe ser un objeto JSON")
    return data


def generate_snippet(
    description: str,
    language: str = "python",
    prefix: str = "",
    client: Optional[AIClient] = None,
    model: Optional[str] = None,
) -> Snippet:
    description = str(description or "").strip()
    language = str(language or "python").strip().lower()
    if not description:
        raise ValueError("La descripción del snippet no puede estar vacía")
    if not language or not re.fullmatch(r"[a-z0-9_+-]{1,30}", language):
        raise ValueError("Lenguaje inválido")

    requested_prefix = str(prefix or "").strip()
    if requested_prefix and not _PREFIX_RE.fullmatch(requested_prefix):
        raise ValueError("El prefijo debe empezar con letra o guion bajo")

    active_client = client or AIClient().backend_for("snippet")
    if model:
        active_model = model
    else:
        # T-125: el modelo debe corresponder al backend real del cliente,
        # no al backend global (que puede ser distinto para este rol).
        resolver = getattr(active_client, "resolve_model", None)
        active_model = (
            resolver()
            if callable(resolver)
            else config.get("AI_MODEL", "gemini/gemini-2.0-flash")
        )
    prompt = build_create_snippet_prompt(language, description, requested_prefix)
    response = active_client.chat_completion(
        messages=[{"role": "user", "content": prompt}],
        model=active_model,
    )
    content = response.choices[0].message.content or ""
    data = _parse_response(content)

    body = str(data.get("body", ""))
    if not body.strip() or len(body) > _MAX_BODY_CHARS:
        raise ValueError("El cuerpo del snippet está vacío o es demasiado largo")
    if _SECRET_RE.search(body):
        raise ValueError("El snippet generado contiene posibles secretos")

    final_prefix = str(data.get("prefix") or requested_prefix or "snippet").strip()
    if not _PREFIX_RE.fullmatch(final_prefix):
        raise ValueError("El modelo devolvió un prefijo inválido")

    final_description = str(data.get("description") or description).strip()[:200]
    return Snippet(
        prefix=final_prefix,
        body=body,
        description=final_description,
        language=language,
    )


def snippet_library_path(workspace_root: str, language: str) -> Path:
    return Path(workspace_root) / ".nano" / "snippets" / f"{language}.json"


def save_snippet(snippet: Snippet, workspace_root: str) -> Path:
    target = snippet_library_path(workspace_root, snippet.language)
    target.parent.mkdir(parents=True, exist_ok=True)

    snippets = []
    if target.exists():
        snippets = load_snippet_file(target, snippet.language)

    snippets = [item for item in snippets if item.prefix != snippet.prefix]
    snippets.append(snippet)
    payload = {
        "language": snippet.language,
        "snippets": {
            item.prefix: {
                "body": item.body,
                "description": item.description,
            }
            for item in snippets
        },
    }
    target.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return target
