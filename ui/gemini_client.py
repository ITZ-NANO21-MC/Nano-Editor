"""Cliente de chat unificado sobre AIClient (LiteLLM, OpenCode ACP/CLI/SDK)."""
import re
from collections.abc import Callable

from ai.backend import get_backend, is_opencode_backend
from ai.client import AIClient
from config import config

_THINKING_BLOCK = re.compile(r"<thinking>.*?</thinking>", re.DOTALL)


class GeminiClient:
    """Wrapper que mantiene la interfaz legacy y permite fijar un backend concreto."""

    def __init__(self, backend_name: str | None = None, backend=None) -> None:
        if backend is not None:
            self.ai_client = AIClient(backend=backend)
            self.backend_name = str(getattr(backend, "name", backend_name or "litellm")).strip().lower()
            self.ai_client.pinned = True
        elif backend_name:
            name = str(backend_name).strip().lower()
            self.ai_client = AIClient(backend=get_backend(name))
            self.backend_name = name
            self.ai_client.pinned = True
        else:
            self.ai_client = AIClient().backend_for("assistant")
            self.backend_name = self.ai_client.backend.name
        self.timeout: int = config.get_int("AI_TIMEOUT", 60)

    def resolve_model(self) -> str:
        """Modelo coherente con el backend efectivo de esta vista."""
        if is_opencode_backend(self.backend_name):
            return str(config.get("OPENCODE_MODEL", "opencode/hy4-flash-free"))
        return str(config.get("AI_MODEL", "gemini/gemini-2.0-flash"))

    def run_gemini(self, query: str, callback: Callable[[str], None]) -> None:
        """Mantiene el nombre legacy para compatibilidad."""
        model_to_use = self.resolve_model()
        self.ai_client.generate_content(query, model_to_use, callback)

    def run_gemini_stream(self, query: str):
        """Devuelve los chunks del backend seleccionado, sin bloques <thinking> de ACP."""
        model_to_use = self.resolve_model()
        for chunk in self.ai_client.stream_content(query, model_to_use):
            if not chunk:
                continue
            cleaned = _THINKING_BLOCK.sub("", str(chunk))
            if cleaned:
                yield cleaned
