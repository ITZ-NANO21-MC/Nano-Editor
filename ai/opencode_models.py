"""Catálogo de modelos disponible en la CLI de OpenCode."""
from __future__ import annotations

import json
import subprocess
import time
from urllib import request as urllib_request

_CACHE_TTL = 60.0
_CONSOLE_URL = "https://opencode.ai/inference/v1/models"
_cache: dict[str, list[str]] = {}
_cache_at: float = 0.0


def clear_cache() -> None:
    """Invalidar la caché del catálogo."""
    global _cache, _cache_at
    _cache = {}
    _cache_at = 0.0


def _console_models() -> dict[str, list[str]]:
    """Modelos del catálogo de OpenCode Console (bajo el proveedor ``opencode``)."""
    try:
        request = urllib_request.Request(
            _CONSOLE_URL,
            headers={"User-Agent": "NanoEditor/4.0", "Accept": "application/json"},
        )
        with urllib_request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception:
        return {}
    if not isinstance(payload, dict):
        return {}
    names: set[str] = set()
    for item in payload.get("data", []) or []:
        if not isinstance(item, dict):
            continue
        model_id = str(item.get("id") or "").strip()
        if model_id and "/" not in model_id:
            names.add(model_id)
    return {"opencode": sorted(names)} if names else {}


def list_models() -> dict[str, list[str]]:
    """Devolver ``{proveedor: [modelo, ...]}`` desde ``opencode models``.

    Ante cualquier error (CLI ausente, timeout, salida inesperada) devuelve un
    diccionario vacío para no romper la configuración de IA.
    """
    global _cache, _cache_at
    now = time.monotonic()
    if _cache and now - _cache_at < _CACHE_TTL:
        return {provider: list(names) for provider, names in _cache.items()}

    models: dict[str, list[str]] = {}
    try:
        result = subprocess.run(
            ["opencode", "models"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            for line in (result.stdout or "").splitlines():
                entry = line.strip()
                if not entry or "/" not in entry:
                    continue
                provider, model = entry.split("/", 1)
                if provider and model:
                    models.setdefault(provider, []).append(model)
    except (OSError, subprocess.TimeoutExpired):
        pass

    for provider, names in _console_models().items():
        existing = set(models.get(provider, []))
        models[provider] = sorted(existing | set(names))

    if not models:
        return {}
    _cache = {provider: list(names) for provider, names in models.items()}
    _cache_at = now
    return {provider: list(names) for provider, names in _cache.items()}
