"""Lectura segura de contenido web para el tool read_url_content."""
from __future__ import annotations

import ipaddress
import json
import socket
from html.parser import HTMLParser
from typing import Optional
from urllib import error as urllib_error
from urllib import parse as urllib_parse
from urllib import request as urllib_request

from config import config
from logger import logger

_MAX_BYTES = 2 * 1024 * 1024
_MAX_TEXT_CHARS = 12000
_ALLOWED_CONTENT_TYPES = {
    "text/html",
    "text/plain",
    "text/xml",
    "application/json",
    "application/xml",
    "application/xhtml+xml",
}
_SKIP_TAGS = {"script", "style", "noscript", "iframe", "svg", "template"}
_BLOCK_TAGS = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section"}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.title_parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag == "title" and self._skip_depth == 0:
            self._in_title = True
        if tag in _BLOCK_TAGS and self._skip_depth == 0:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in _SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
            return
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
        else:
            self.parts.append(data)

    @property
    def text(self) -> str:
        return " ".join("".join(self.parts).split())

    @property
    def title(self) -> str:
        return " ".join("".join(self.title_parts).split())


class _SafeRedirectHandler(urllib_request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _is_disallowed_ip(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_url(url: str) -> urllib_parse.ParseResult:
    """Validar esquema, credenciales, puerto y destino de red."""
    parsed = urllib_parse.urlparse(str(url or "").strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("sólo se permiten URLs http/https")
    if parsed.username or parsed.password:
        raise ValueError("la URL no debe incluir credenciales")
    host = parsed.hostname
    if not host:
        raise ValueError("la URL no incluye un host")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("puerto inválido") from exc
    if port not in (None, 80, 443):
        raise ValueError("sólo se permiten los puertos 80 y 443")
    if host.lower() in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
        raise ValueError("host no permitido")
    try:
        literal_ip = ipaddress.ip_address(host)
    except ValueError:
        literal_ip = None
    if literal_ip is not None and _is_disallowed_ip(str(literal_ip)):
        raise ValueError("la URL apunta a una IP privada o reservada")

    infos = socket.getaddrinfo(
        host,
        port or (443 if parsed.scheme == "https" else 80),
        type=socket.SOCK_STREAM,
    )
    if not infos:
        raise ValueError("no se pudo resolver el host")
    for info in infos:
        if _is_disallowed_ip(info[4][0]):
            raise ValueError("la URL apunta a una IP privada o reservada")
    return parsed


def open_url(request: urllib_request.Request, timeout: int):
    opener = urllib_request.build_opener(_SafeRedirectHandler())
    return opener.open(request, timeout=timeout)


def _read_limited(response, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = response.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError(f"contenido mayor a {max_bytes} bytes")
        chunks.append(chunk)
    return b"".join(chunks)


def _decode(raw: bytes, headers) -> str:
    charset = None
    if headers is not None and hasattr(headers, "get_content_charset"):
        charset = headers.get_content_charset()
    return raw.decode(charset or "utf-8", errors="replace")


def read_url_content(url: str, max_chars: int = 6000) -> str:
    """Descargar una URL pública y devolver su texto como dato no confiable."""
    try:
        url = str(url or "").strip()
        if not url:
            return "❌ Error: la URL no puede estar vacía"
        validate_url(url)

        try:
            limit = int(max_chars)
        except (TypeError, ValueError):
            return "❌ Error: max_chars debe ser un número"
        limit = max(500, min(limit, _MAX_TEXT_CHARS))

        timeout = config.get_int("URL_READ_TIMEOUT", config.get_int("AI_TIMEOUT", 15))
        request = urllib_request.Request(
            url,
            headers={"User-Agent": "NanoEditor/1.0 (read_url_content)"},
            method="GET",
        )
        with open_url(request, timeout) as response:
            headers = response.headers
            content_type = headers.get_content_type().lower() if headers else ""
            if content_type and content_type not in _ALLOWED_CONTENT_TYPES:
                return f"⚠️ Tipo de contenido no soportado: {content_type}"
            raw = _read_limited(response, _MAX_BYTES)
            text = _decode(raw, headers)

        title = ""
        if content_type in ("text/html", "application/xhtml+xml"):
            extractor = _TextExtractor()
            extractor.feed(text)
            title = extractor.title[:200]
            text = extractor.text

        return json.dumps(
            {
                "url": url,
                "title": title,
                "content_type": content_type,
                "text": text[:limit],
                "truncated": len(text) > limit,
            },
            ensure_ascii=False,
        )

    except ValueError as exc:
        if "contenido mayor" in str(exc):
            return f"⚠️ {exc}"
        return f"❌ URL no permitida: {exc}"
    except urllib_error.HTTPError as exc:
        if exc.code == 404:
            return "⚠️ HTTP 404: la URL no existe"
        if exc.code == 403:
            return "🚫 HTTP 403: acceso denegado por el servidor"
        return f"⚠️ Error HTTP {exc.code} al leer la URL"
    except urllib_error.URLError as exc:
        logger.error(f"Error de red en read_url_content: {exc.reason}")
        return "⚠️ Error de red: no se pudo leer la URL"
    except TimeoutError:
        return "⏱️ Timeout: la lectura de la URL tardó demasiado"
    except Exception as exc:
        logger.error(f"Error inesperado en read_url_content: {exc}")
        return f"⚠️ Error inesperado al leer la URL: {exc}"
