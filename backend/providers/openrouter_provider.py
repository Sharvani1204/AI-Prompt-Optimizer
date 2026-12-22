import os
import time
from typing import Optional
import requests
from .base import BaseLLMProvider, ProviderResult


class OpenRouterProvider(BaseLLMProvider):
    provider_name = "openrouter"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        super().__init__(api_key=api_key or os.environ.get("OPENROUTER_API_KEY"), timeout=timeout)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        prompt: str,
        model_name: str = "anthropic/claude-opus-5.6",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_mime_type: Optional[str] = None,
    ) -> ProviderResult:
        target_model = (model_name or "").strip() or os.environ.get("OPENROUTER_MODEL", "anthropic/claude-opus-5.6")
        if not self.is_configured():
            return ProviderResult(
                provider=self.provider_name,
                model_name=target_model,
                text="",
                error="OPENROUTER_API_KEY is not configured.",
            )
        t0 = time.perf_counter()
        try:
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": target_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
                timeout=self.timeout,
            )
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            if resp.status_code in (401, 403):
                return ProviderResult(provider=self.provider_name, model_name=target_model, text="", latency_ms=elapsed, error="OpenRouter authentication failed. Check OPENROUTER_API_KEY.")
            if resp.status_code in (402, 429):
                return ProviderResult(provider=self.provider_name, model_name=target_model, text="", latency_ms=elapsed, error="OpenRouter rate limit or quota exceeded.")
            if resp.status_code == 404:
                return ProviderResult(provider=self.provider_name, model_name=target_model, text="", latency_ms=elapsed, error=f"OpenRouter model '{target_model}' is unavailable.")
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            text = ((choices[0].get("message") or {}).get("content", "") if choices else "") or ""
            if not text.strip():
                return ProviderResult(provider=self.provider_name, model_name=target_model, text="", latency_ms=elapsed, error="OpenRouter returned an empty response.")
            usage = data.get("usage") or {}
            return ProviderResult(
                provider=self.provider_name,
                model_name=target_model,
                text=text,
                is_simulated=False,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
                latency_ms=elapsed,
            )
        except requests.exceptions.Timeout:
            return ProviderResult(provider=self.provider_name, model_name=target_model, text="", latency_ms=round((time.perf_counter() - t0) * 1000.0, 2), error="OpenRouter request timed out.")
        except Exception as exc:
            return ProviderResult(provider=self.provider_name, model_name=target_model, text="", latency_ms=round((time.perf_counter() - t0) * 1000.0, 2), error=f"OpenRouter request failed: {type(exc).__name__}")
