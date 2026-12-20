from typing import Optional
from .base import BaseLLMProvider
from .openai_provider import OpenAIProvider
from .gemini_provider import GeminiProvider
from .anthropic_provider import AnthropicProvider
from .groq_provider import GroqProvider


def get_provider(model_name: str, api_key: Optional[str] = None, timeout: float = 20.0) -> BaseLLMProvider:
    low = (model_name or "").lower()
    if "gemini" in low:
        return GeminiProvider(api_key=api_key, timeout=timeout)
    if "claude" in low or "anthropic" in low:
        return AnthropicProvider(api_key=api_key, timeout=timeout)
    if "llama" in low or "groq" in low:
        return GroqProvider(api_key=api_key, timeout=timeout)
    return OpenAIProvider(api_key=api_key, timeout=timeout)
