"""Catálogo de modelos disponible en la CLI de OpenCode."""
from __future__ import annotations

import subprocess
import time

_CACHE_TTL = 60.0
_cache: dict[str, list[str]] = {}
_cache_at: float = 0.0


def clear_cache() -> None:
    """Invalidar la caché del catálogo."""
    global _cache, _cache_at
    _cache = {}
    _cache_at = 0.0


def list_models() -> dict[str, list[str]]:
    """Devolver ``{proveedor: [modelo, ...]}`` desde ``opencode models``.

    Ante cualquier error (CLI ausente, timeout, salida inesperada) devuelve un
    diccionario vacío para no romper la configuración de IA.
    """
    global _cache, _cache_at
    now = time.monotonic()
    if _cache and now - _cache_at < _CACHE_TTL:
        return _cache
    try:
        result = subprocess.run(
            ["opencode", "models"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if result.returncode != 0:
        return {}
    models: dict[str, list[str]] = {}
    for line in (result.stdout or "").splitlines():
        entry = line.strip()
        if not entry or "/" not in entry:
            continue
        provider, model = entry.split("/", 1)
        if provider and model:
            models.setdefault(provider, []).append(model)
    if not models:
        return {}
    _cache = models
    _cache_at = now
    return models
