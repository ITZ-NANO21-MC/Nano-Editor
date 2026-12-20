"""T-126: ninguna excepción de IA debe aparecer como autocompletado."""
import pytest

from config import config


LITELLM_ERROR = (
    "⚠️ Error: litellm.BadRequestError: LLM Provider NOT provided. "
    "Pass in the LLM provider you are trying to call. "
    "You passed model=opencode/big-pickle "
    "Learn more: https://docs.litellm.ai/docs/providers"
)


def _engine():
    from ai.completion import AICompletionEngine

    return AICompletionEngine.__new__(AICompletionEngine)


@pytest.mark.parametrize("text", [
    LITELLM_ERROR,
    "LLM Provider NOT provided. Pass in the LLM provider",
    "litellm.BadRequestError: something failed",
    "⚠️ OpenCode: no se pudo completar",
    "🚫 Auth Error: check your API key",
    "Consulta https://docs.litellm.ai/docs/providers",
])
def test_error_like_text_is_rejected(text):
    assert _engine()._is_error_like_text(text) is True


def test_call_ai_completion_discards_error_response():
    from ai.completion import AICompletionEngine

    engine = _engine()
    engine.ai = type("Fake", (), {"complete_code_sync": lambda self, prompt: LITELLM_ERROR})()
    assert engine._call_ai_completion("prompt") is None


def test_parse_and_extract_discard_error_response():
    engine = _engine()
    assert engine._parse_ai_response(LITELLM_ERROR, {}) == []
    assert engine._extract_completions_from_text(LITELLM_ERROR, {}) == []


def test_litellm_model_never_receives_opencode_model(monkeypatch):
    from ai import client as client_module

    monkeypatch.setattr(
        config, "get", lambda key, default=None: (
            "gemini/gemini-2.0-flash" if key == "AI_MODEL" else default
        )
    )
    assert client_module.litellm_model("opencode/big-pickle") == "gemini/gemini-2.0-flash"
    assert client_module.litellm_model("gemini/gemini-2.5-flash") == "gemini/gemini-2.5-flash"

    monkeypatch.setattr(
        config, "get", lambda key, default=None: (
            "opencode/big-pickle" if key == "AI_MODEL" else default
        )
    )
    assert client_module.litellm_model("opencode/x") == "gemini/gemini-2.0-flash"


def test_generate_content_fallback_uses_valid_model(monkeypatch):
    from ai import client as client_module

    class _Broken:
        name = "opencode-cli"

        def generate_content(self, prompt, model, tools=None, callback=None):
            raise RuntimeError("CLI no disponible")

    class _LiteLLMFake:
        name = "litellm"

        def __init__(self):
            self.model = None

        def generate_content(self, prompt, model, tools=None, callback=None):
            self.model = model
            return "completión válida"

    monkeypatch.setattr(config, "get", lambda key, default=None: (
        "gemini/gemini-2.0-flash" if key == "AI_MODEL" else default
    ))
    fake_llm = _LiteLLMFake()
    monkeypatch.setattr(
        client_module, "get_backend",
        lambda name=None: fake_llm if name == "litellm" else _Broken(),
    )
    client = client_module.AIClient(backend=_Broken())
    assert client.generate_content("prompt", "opencode/big-pickle") == "completión válida"
    assert fake_llm.model == "gemini/gemini-2.0-flash"
