import os
import time
from typing import Optional
import requests
from .base import BaseLLMProvider, ProviderResult


class GeminiProvider(BaseLLMProvider):
    provider_name = "gemini"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        super().__init__(api_key=api_key or os.environ.get("GEMINI_API_KEY"), timeout=timeout)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(self, prompt: str, model_name: str = "gemini-1.5-pro", max_tokens: int = 800, temperature: float = 0.7) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                error="GEMINI_API_KEY is not configured.",
            )
        t0 = time.perf_counter()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        try:
            resp = requests.post(
                url,
                params={"key": self.api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            elapsed = (time.perf_counter() - t0) * 1000.0
            candidates = data.get("candidates") or []
            text = ""
            if candidates:
                parts = (candidates[0].get("content") or {}).get("parts") or []
                text = "".join(p.get("text", "") for p in parts)
            usage = data.get("usageMetadata") or {}
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text=text,
                is_simulated=False,
                prompt_tokens=usage.get("promptTokenCount"),
                completion_tokens=usage.get("candidatesTokenCount"),
                total_tokens=usage.get("totalTokenCount"),
                latency_ms=round(elapsed, 2),
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                latency_ms=round(elapsed, 2),
                error=f"Gemini request failed: {exc}",
            )
