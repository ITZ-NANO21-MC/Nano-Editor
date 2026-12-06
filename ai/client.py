import litellm
from types import SimpleNamespace
from typing import Callable, Dict, Optional, Generator
from config import config
from logger import logger

class AIClient:
    """Unified AI client using LiteLLM to support multiple providers."""
    
    def __init__(self) -> None:
        self.timeout: int = config.get_int('AI_TIMEOUT', 60)
        # Drop unsupported params for some providers
        litellm.drop_params = True

    def _get_api_key(self, model: str) -> Optional[str]:
        """Determine API key based on model provider."""
        if model.startswith("gemini/"):
            return config.get('GEMINI_API_KEY')
        elif model.startswith("openai/"):
            return config.get('OPENAI_API_KEY')
        elif model.startswith("claude/") or model.startswith("anthropic/"):
            return config.get('ANTHROPIC_API_KEY')
        elif model.startswith("deepseek/"):
            return config.get('DEEPSEEK_API_KEY')
        # Add more providers as needed
        return None

    def _handle_error(self, e: Exception, model: str) -> str:
        """Format friendly error messages from exceptions."""
        err_str = str(e)
        logger.error(f"AI Error ({model}): {err_str}")
        
        if "AuthenticationError" in str(type(e).__name__) or "401" in err_str:
            return f"🚫 Auth Error: Check your API Key for {model}."
        elif "RateLimitError" in str(type(e).__name__) or "429" in err_str:
            return f"⏳ Rate Limit: You are sending requests too fast to {model}."
        elif "NotFoundError" in str(type(e).__name__) or "404" in err_str:
            return f"❌ Model Not Found: {model} is not available."
        elif "Timeout" in str(type(e).__name__) or "timed out" in err_str.lower():
            return f"⏱️ Timeout: The request to {model} took too long (> {self.timeout}s)."
        elif "ServiceUnavailable" in str(type(e).__name__) or "503" in err_str:
            return f"🔌 Service Unavailable: {model} provider is down."
            
        return f"⚠️ Error: {err_str}"

    def generate_content(
        self, 
        prompt: str, 
        model: str, 
        tools: Optional[list] = None,
        callback: Optional[Callable[[str, Optional[list]], None]] = None
    ) -> str:
        """Generate content from prompt using LiteLLM."""
        api_key = self._get_api_key(model)
        
        try:
            kwargs = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "api_key": api_key,
                "timeout": self.timeout
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
            
            response = litellm.completion(**kwargs)
            
            message = response.choices[0].message
            content = message.content or ""
            tool_calls = message.tool_calls if hasattr(message, "tool_calls") else None
            
            if callback:
                # Callback signature changes to (content, tool_calls)
                # But to maintain backward compatibility, we check signature or just pass content if tool_calls is None
                # However, for agent usage, we will use a dedicated callback that expects both.
                try:
                    callback(content, tool_calls)
                except TypeError:
                    # Fallback for old callbacks that only expect content
                    callback(content)
                    
            return content

        except Exception as e:
            error_msg = self._handle_error(e, model)
            if callback:
                try:
                    callback(error_msg, None)
                except TypeError:
                    callback(error_msg)
            return error_msg

    def chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        stream: bool = False
    ):
        """
        Request a chat completion with support for tool calling.
        Returns the full LiteLLM response object.
        """
        api_key = self._get_api_key(model)
        
        try:
            kwargs = {
                "model": model,
                "messages": messages,
                "api_key": api_key,
                "timeout": self.timeout,
                "stream": stream
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
                
            return litellm.completion(**kwargs)

        except Exception as e:
            logger.error(f"Chat Completion Error: {e}")
            raise e

    def stream_chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        on_delta: Optional[Callable[[str], None]] = None,
    ):
        """Stream a chat completion and return the assembled response object."""
        api_key = self._get_api_key(model)
        try:
            kwargs = {
                "model": model,
                "messages": messages,
                "api_key": api_key,
                "timeout": self.timeout,
                "stream": True,
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            content_parts: list[str] = []
            tool_calls: Dict[int, dict] = {}
            for chunk in litellm.completion(**kwargs):
                delta = chunk.choices[0].delta
                text = getattr(delta, "content", None)
                if text:
                    content_parts.append(text)
                    if on_delta:
                        on_delta(text)
                for item in getattr(delta, "tool_calls", None) or []:
                    index = getattr(item, "index", 0)
                    entry = tool_calls.setdefault(
                        index,
                        {"id": None, "type": "function", "function": {"name": "", "arguments": ""}},
                    )
                    if getattr(item, "id", None):
                        entry["id"] = item.id
                    function = entry["function"]
                    item_function = getattr(item, "function", None)
                    if item_function is not None:
                        if getattr(item_function, "name", None):
                            function["name"] += item_function.name
                        if getattr(item_function, "arguments", None):
                            function["arguments"] += item_function.arguments

            message = SimpleNamespace(
                content="".join(content_parts),
                tool_calls=[
                    SimpleNamespace(
                        id=entry["id"] or f"call_{index}",
                        type="function",
                        function=SimpleNamespace(**entry["function"]),
                    )
                    for index, entry in sorted(tool_calls.items())
                ] or None,
            )
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

        except Exception as e:
            logger.error(f"Stream Chat Completion Error: {e}")
            raise e

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        """Stream content from prompt using LiteLLM."""
        api_key = self._get_api_key(model)
        
        try:
            response = litellm.completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                api_key=api_key,
                stream=True,
                timeout=self.timeout
            )
            
            for chunk in response:
                content = chunk.choices[0].delta.content
                if content:
                    yield content

        except Exception as e:
            yield f"\n\n[{self._handle_error(e, model)}]"
