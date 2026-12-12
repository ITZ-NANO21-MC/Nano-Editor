"""Catálogo de modelos de LiteLLM y listado vivo por proveedor."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Callable, Optional
from urllib import error as urllib_error
from urllib import request as urllib_request

from config import config

_PROVIDER_PREFIX = {
    "Gemini": "gemini",
    "OpenAI": "openai",
    "Anthropic": "anthropic",
    "DeepSeek": "deepseek",
    "Groq": "groq",
    "Ollama": "ollama",
}
_ENV_KEY = {
    "Gemini": "GEMINI_API_KEY",
    "OpenAI": "OPENAI_API_KEY",
    "Anthropic": "ANTHROPIC_API_KEY",
    "DeepSeek": "DEEPSEEK_API_KEY",
    "Groq": "GROQ_API_KEY",
    "Ollama": "OLLAMA_API_BASE",
}
_ENDPOINTS = {
    "Gemini": "https://generativelanguage.googleapis.com/v1beta/models",
    "OpenAI": "https://api.openai.com/v1/models",
    "Anthropic": "https://api.anthropic.com/v1/models",
    "DeepSeek": "https://api.deepseek.com/models",
    "Groq": "https://api.groq.com/openai/v1/models",
    "Ollama": "http://localhost:11434/api/tags",
}
_EXCLUDE_WORDS = ("image", "video", "audio", "embedding", "moderation", "realtime")
_MAX_MODELS = 200


def providers() -> list[str]:
    return list(_PROVIDER_PREFIX)


def api_key_env(provider: str) -> str:
    return _ENV_KEY.get(str(provider), "")


def _normalized(model: str, prefix: str) -> Optional[str]:
    name = str(model or "").strip()
    if not name or len(name) > 120:
        return None
    lowered = name.lower()
    if any(word in lowered for word in _EXCLUDE_WORDS):
        return None
    if name.startswith("models/"):
        name = name.split("/", 1)[1]
    if "/" in name:
        return name
    return f"{prefix}/{name}"


def local_models(provider: str = "", limit: int = _MAX_MODELS) -> list[str]:
    import litellm

    prefix = _PROVIDER_PREFIX.get(str(provider)) if provider else None
    if provider and not prefix:
        return []
    keys = [prefix] if prefix else list(_PROVIDER_PREFIX.values())
    names: set[str] = set()
    for key in keys:
        for model in litellm.models_by_provider.get(key, []) or []:
            normalized = _normalized(model, key)
            if normalized:
                names.add(normalized)
    return sorted(names)[: max(1, min(int(limit or _MAX_MODELS), _MAX_MODELS))]


def _request(provider: str, url: str, key: str, opener, timeout: int) -> dict:
    headers = {"Accept": "application/json"}
    if provider == "Gemini":
        headers["x-goog-api-key"] = key
    elif provider == "Anthropic":
        headers["x-api-key"] = key
        headers["anthropic-version"] = "2023-06-01"
    elif key:
        headers["Authorization"] = f"Bearer {key}"
    request = urllib_request.Request(url, headers=headers, method="GET")
    with opener(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def _parse_models(provider: str, payload: dict) -> list[str]:
    prefix = _PROVIDER_PREFIX.get(provider, provider.lower())
    if provider == "Ollama":
        raw = payload.get("models", []) or []
        values = [item.get("name") for item in raw if isinstance(item, dict)]
    elif provider == "Gemini":
        raw = payload.get("models", []) or []
        values = [item.get("name") for item in raw if isinstance(item, dict)]
    else:
        raw = payload.get("data", []) or []
        values = [item.get("id") for item in raw if isinstance(item, dict)]
    models = []
    for value in values:
        normalized = _normalized(value, prefix)
        if normalized and normalized not in models:
            models.append(normalized)
    return models[:_MAX_MODELS]


def fetch_live_models(
    provider: str,
    opener: Optional[Callable] = None,
    timeout: Optional[int] = None,
) -> list[str]:
    name = str(provider)
    endpoint = _ENDPOINTS.get(name)
    if not endpoint:
        raise ValueError(f"proveedor sin listado vivo: {name}")
    env_key = _ENV_KEY.get(name, "")
    key = config.get(env_key, "") if env_key else ""
    if name != "Ollama" and not key:
        raise ValueError(f"{env_key} no configurada")
    if name == "Ollama" and not key:
        endpoint = config.get("OLLAMA_API_BASE", endpoint).rstrip("/") + "/api/tags"
    active_opener = opener or urllib_request.urlopen
    active_timeout = timeout or config.get_int("AI_TIMEOUT", 15)
    try:
        payload = _request(
            name,
            endpoint,
            key,
            lambda request, timeout: active_opener(request, timeout=timeout),
            active_timeout,
        )
    except urllib_error.HTTPError as error:
        if error.code in (401, 403):
            raise RuntimeError(f"🚫 {env_key} inválida o sin permisos") from error
        if error.code == 429:
            raise RuntimeError("⏳ Rate limit al listar modelos") from error
        raise RuntimeError(f"⚠️ Error HTTP {error.code} al listar modelos") from error
    except urllib_error.URLError as error:
        raise RuntimeError(f"⚠️ No se pudo contactar con {name}: {error.reason}") from error
    except (json.JSONDecodeError, ValueError) as error:
        raise RuntimeError(f"⚠️ Respuesta inválida de {name}: {error}") from error
    return _parse_models(name, payload)


def _cache_path(workspace_root: str = "") -> Path:
    return Path(workspace_root or os.getcwd()) / ".nano" / "model_catalog.json"


def save_cached_models(
    catalog: dict[str, list[str]],
    workspace_root: str = "",
) -> Path:
    """Guardar el catálogo de modelos en ``.nano/model_catalog.json``."""
    target = _cache_path(workspace_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": time.time(),
        "source": "live",
        "providers": {str(k): list(v) for k, v in catalog.items()},
    }
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temporary, target)
    return target


def load_cached_models(
    workspace_root: str = "",
    max_age: Optional[float] = None,
) -> dict[str, list[str]]:
    """Leer el catálogo cacheado; devuelve ``{}`` si no existe o es inválido."""
    try:
        payload = json.loads(_cache_path(workspace_root).read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    if max_age is not None:
        try:
            if time.time() - float(payload.get("updated_at", 0)) > max_age:
                return {}
        except (TypeError, ValueError):
            return {}
    providers = payload.get("providers")
    if not isinstance(providers, dict):
        return {}
    return {
        str(name): [str(model) for model in models]
        for name, models in providers.items()
        if isinstance(models, list)
    }


def catalog_for(provider: str, prefer_live: bool = True, opener: Optional[Callable] = None) -> tuple[list[str], str]:
    if prefer_live:
        try:
            models = fetch_live_models(provider, opener=opener)
            if models:
                return models, "live"
        except Exception:
            pass
    return local_models(provider), "local"
