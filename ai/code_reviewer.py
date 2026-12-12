"""Revisión automática de código con contexto mínimo y sin secretos."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, List, Optional

from ai.client import AIClient
from ai.utils import clean_ai_json_response
from config import config

_MAX_CODE_CHARS = 4000
_MAX_FINDINGS = 5
_SECRET_RE = re.compile(
    r"(api[_-]?key|token|secret|password|authorization)\s*[:=]\s*['\"]?[^\s'\"\n]+",
    re.IGNORECASE,
)
_FORBIDDEN_NAMES = {".env", ".env.local", ".env.production", "id_rsa", "credentials.json"}
_FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


def redact_secrets(text: str) -> str:
    return _SECRET_RE.sub(lambda match: f"{match.group(1)}=***", str(text or ""))


def resolve_review_path(path: str, workspace_root: Optional[str] = None) -> Path:
    raw = str(path or "").strip()
    if not raw:
        raise ValueError("la ruta no puede estar vacía")
    target = Path(raw)
    if workspace_root and not target.is_absolute():
        target = Path(workspace_root) / target
    target = target.resolve()
    if workspace_root and not target.is_relative_to(Path(workspace_root).resolve()):
        raise ValueError("la ruta está fuera del workspace")
    if target.name.lower() in _FORBIDDEN_NAMES or target.suffix.lower() in _FORBIDDEN_SUFFIXES:
        raise ValueError("el archivo puede contener secretos")
    if not target.is_file():
        raise ValueError("el archivo no existe")
    return target


def build_code_review_prompt(path: str, code: str, focus: str = "") -> str:
    detail = f" Focus only on: {focus[:200]}." if focus else ""
    return (
        f"Review this file for correctness, security and maintainability.{detail}\n"
        "Return ONLY valid JSON: "
        '{"findings":[{"severity":"high|medium|low","line":0,"message":"short text"}]}.\n'
        f"Maximum {_MAX_FINDINGS} findings. Do not echo secrets or repeat the whole file.\n"
        f"File: {path}\n\nCode:\n{code}"
    )


def _normalize_findings(data: Any) -> List[dict]:
    raw = data.get("findings") if isinstance(data, dict) else None
    if not isinstance(raw, list):
        raise ValueError("la respuesta debe incluir una lista 'findings'")
    findings = []
    for item in raw[:_MAX_FINDINGS]:
        if not isinstance(item, dict):
            continue
        severity = str(item.get("severity", "low")).lower()
        if severity not in ("high", "medium", "low"):
            severity = "low"
        try:
            line = max(0, int(item.get("line", 0) or 0))
        except (TypeError, ValueError):
            line = 0
        message = str(item.get("message", "")).strip()[:300]
        if message:
            findings.append({"severity": severity, "line": line, "message": message})
    return findings


def review_code(
    path: str,
    focus: str = "",
    workspace_root: Optional[str] = None,
    client: Optional[AIClient] = None,
    model: Optional[str] = None,
) -> str:
    try:
        target = resolve_review_path(path, workspace_root)
        raw = target.read_text(encoding="utf-8", errors="replace")[:_MAX_CODE_CHARS]
        if not raw.strip():
            return f"⚠️ El archivo está vacío: {target.name}"

        active_client = client or AIClient().backend_for("terminal")
        active_model = model or config.get("AI_MODEL", "gemini/gemini-2.0-flash")
        prompt = build_code_review_prompt(target.name, redact_secrets(raw), str(focus or ""))
        response = active_client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model=active_model,
        )
        content = response.choices[0].message.content or ""
        findings = _normalize_findings(json.loads(clean_ai_json_response(content)))
        return json.dumps(
            {
                "path": str(target),
                "summary": f"{len(findings)} hallazgos",
                "findings": findings,
            },
            ensure_ascii=False,
        )
    except ValueError as exc:
        return f"❌ No se pudo revisar el código: {exc}"
    except OSError as exc:
        return f"⚠️ Error leyendo el archivo: {exc}"
    except Exception as exc:
        return f"⚠️ Error en code_review: {exc}"
