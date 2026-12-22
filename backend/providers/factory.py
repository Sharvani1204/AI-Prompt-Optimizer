from typing import Dict, List, Optional
from .base import BaseLLMProvider
from .openai_provider import OpenAIProvider
from .gemini_provider import GeminiProvider
from .anthropic_provider import AnthropicProvider
from .groq_provider import GroqProvider
from .openrouter_provider import OpenRouterProvider

PROVIDER_SUPPORTED_MODELS: Dict[str, List[str]] = {
    "openai": ["gpt-4o", "gpt-4o-mini"],
    "gemini": ["gemini-3.5-flash-lite", "gemini-1.5-pro", "gemini-1.5-flash"],
    "anthropic": ["claude-sonnet-5", "claude-3-haiku-20240307"],
    "groq": ["openai/gpt-oss-20b"],
    "openrouter": ["anthropic/claude-opus-5.6"],
}

MODEL_TO_PROVIDER: Dict[str, str] = {
    model_id: provider
    for provider, models in PROVIDER_SUPPORTED_MODELS.items()
    for model_id in models
}

_PROVIDER_CLASSES = {
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "anthropic": AnthropicProvider,
    "groq": GroqProvider,
    "openrouter": OpenRouterProvider,
}


def resolve_model_provider(model_name: str) -> Optional[str]:
    """Return the provider name for an exact supported model ID, or None if unsupported."""
    key = (model_name or "").strip().lower()
    return MODEL_TO_PROVIDER.get(key)


def get_provider(model_name: str, api_key: Optional[str] = None, timeout: float = 20.0) -> BaseLLMProvider:
    provider_name = resolve_model_provider(model_name)
    if provider_name is None:
        raise ValueError(
            f"Unsupported model name: '{model_name}'. "
            f"Supported providers: {', '.join(PROVIDER_SUPPORTED_MODELS.keys())}."
        )
    return _PROVIDER_CLASSES[provider_name](api_key=api_key, timeout=timeout)
