from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class ProviderResult:
    provider: str
    model_name: str
    text: str
    is_simulated: bool = False
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    latency_ms: Optional[float] = None
    error: Optional[str] = None


class BaseLLMProvider(ABC):
    """Common interface for all LLM providers."""

    provider_name: str = "base"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        self.api_key = api_key
        self.timeout = timeout

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if an API key is available."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        model_name: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_mime_type: Optional[str] = None,
    ) -> ProviderResult:
        """Execute a live generation call. Must not silently substitute simulated responses on failure."""
