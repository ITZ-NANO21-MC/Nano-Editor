"""Búsqueda web con Tavily usando contexto mínimo."""
from __future__ import annotations

import json
from typing import Optional
from urllib import error as urllib_error
from urllib import parse as urllib_parse
from urllib import request as urllib_request

from config import config
from logger import logger

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
_MAX_QUERY_CHARS = 500
_MAX_CONTENT_CHARS = 600
_MAX_ANSWER_CHARS = 600


def _safe_url(url: str) -> bool:
    parsed = urllib_parse.urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _clean_text(value: object, limit: int) -> str:
    text = str(value or "").strip()
    return text[:limit]


def _timeout() -> int:
    return config.get_int("SEARCH_TIMEOUT", config.get_int("AI_TIMEOUT", 20))


def search_web(query: str, max_results: int = 3) -> str:
    """Buscar en la web con Tavily y devolver resultados normalizados."""
    try:
        query = str(query or "").strip()
        if not query:
            return "❌ Error: la consulta de búsqueda no puede estar vacía"
        if len(query) > _MAX_QUERY_CHARS:
            return f"❌ Error: la consulta supera {_MAX_QUERY_CHARS} caracteres"

        try:
            limit = int(max_results)
        except (TypeError, ValueError):
            return "❌ Error: max_results debe ser un número"
        limit = max(1, min(limit, 10))

        api_key = config.get("SEARCH_API_KEY")
        if not api_key:
            return (
                "❌ Error: SEARCH_API_KEY no está configurada. "
                "Añádela a .env para habilitar search_web."
            )

        payload = {
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": limit,
        }
        request = urllib_request.Request(
            TAVILY_SEARCH_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib_request.urlopen(request, timeout=_timeout()) as response:
            raw = response.read().decode("utf-8", errors="replace")

        data = json.loads(raw)
        raw_results = data.get("results", [])
        if not isinstance(raw_results, list):
            raise ValueError("'results' no es una lista")

        results = []
        for item in raw_results[:limit]:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "")
            if not _safe_url(url):
                logger.warning(f"Resultado de búsqueda descartado por URL no segura: {url[:80]}")
                continue
            results.append(
                {
                    "title": _clean_text(item.get("title"), 200),
                    "url": url,
                    "content": _clean_text(item.get("content") or item.get("snippet"), _MAX_CONTENT_CHARS),
                    "score": float(item.get("score", 0) or 0),
                }
            )

        answer = _clean_text(data.get("answer"), _MAX_ANSWER_CHARS)
        return json.dumps(
            {"query": query, "answer": answer, "results": results},
            ensure_ascii=False,
        )

    except urllib_error.HTTPError as exc:
        if exc.code == 401:
            return "🚫 Auth Error: revisa SEARCH_API_KEY (Tavily devolvió 401)"
        if exc.code == 429:
            return "⏳ Rate Limit: demasiadas búsquedas en Tavily; espera antes de reintentar"
        return f"⚠️ Error HTTP {exc.code} en la búsqueda web"
    except urllib_error.URLError as exc:
        logger.error(f"Error de red en search_web: {exc.reason}")
        return "⚠️ Error de red: no se pudo contactar con Tavily"
    except TimeoutError:
        return "⏱️ Timeout: la búsqueda web tardó demasiado"
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error(f"Respuesta inválida de Tavily: {exc}")
        return f"⚠️ Respuesta inválida de Tavily: {exc}"
    except Exception as exc:
        logger.error(f"Error inesperado en search_web: {exc}")
        return f"⚠️ Error inesperado en la búsqueda web: {exc}"
