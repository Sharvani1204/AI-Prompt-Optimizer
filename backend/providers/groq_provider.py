import os
import time
from typing import Optional
import requests
from .base import BaseLLMProvider, ProviderResult


class GroqProvider(BaseLLMProvider):
    provider_name = "groq"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        super().__init__(api_key=api_key or os.environ.get("GROQ_API_KEY"), timeout=timeout)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        prompt: str,
        model_name: str = "llama-3.1-8b-instant",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_mime_type: Optional[str] = None,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                error="GROQ_API_KEY is not configured.",
            )
        t0 = time.perf_counter()
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model_name,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=self.timeout,
            )
            if resp.status_code in (401, 403):
                return ProviderResult(provider=self.provider_name, model_name=model_name, text="", error="Groq authentication failed.")
            if resp.status_code == 429:
                return ProviderResult(provider=self.provider_name, model_name=model_name, text="", error="Groq rate limit exceeded.")
            resp.raise_for_status()
            data = resp.json()
            elapsed = (time.perf_counter() - t0) * 1000.0
            choices = data.get("choices") or []
            text = (choices[0].get("message") or {}).get("content", "") if choices else ""
            finish_reason = choices[0].get("finish_reason") if choices else None
            if not text or not text.strip():
                return ProviderResult(provider=self.provider_name, model_name=model_name, text="", latency_ms=round(elapsed, 2), error="Groq returned an empty response.")
            if finish_reason == "length":
                text = f"{text.rstrip()}\n\n*[Note: Response reached the max token limit.]*"
            usage = data.get("usage") or {}
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text=text,
                is_simulated=False,
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
                latency_ms=round(elapsed, 2),
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                latency_ms=round(elapsed, 2),
                error=f"Groq request failed: {exc}",
            )
