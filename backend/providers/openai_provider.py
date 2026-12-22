import os
import time
from typing import Optional
from .base import BaseLLMProvider, ProviderResult


class OpenAIProvider(BaseLLMProvider):
    provider_name = "openai"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        super().__init__(api_key=api_key or os.environ.get("OPENAI_API_KEY"), timeout=timeout)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        prompt: str,
        model_name: str = "gpt-4o",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_mime_type: Optional[str] = None,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                error="OPENAI_API_KEY is not configured.",
            )
        t0 = time.perf_counter()
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key, timeout=self.timeout)
            resp = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            elapsed = (time.perf_counter() - t0) * 1000.0
            usage = getattr(resp, "usage", None)
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text=resp.choices[0].message.content or "",
                is_simulated=False,
                prompt_tokens=getattr(usage, "prompt_tokens", None) if usage else None,
                completion_tokens=getattr(usage, "completion_tokens", None) if usage else None,
                total_tokens=getattr(usage, "total_tokens", None) if usage else None,
                latency_ms=round(elapsed, 2),
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                latency_ms=round(elapsed, 2),
                error=f"OpenAI request failed: {exc}",
            )
