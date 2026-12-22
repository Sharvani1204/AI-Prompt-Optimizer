import logging
import os
import time
from typing import Optional
import requests
from .base import BaseLLMProvider, ProviderResult

logger = logging.getLogger("PromptOpt.GeminiProvider")


class GeminiProvider(BaseLLMProvider):
    provider_name = "gemini"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        super().__init__(api_key=api_key or os.environ.get("GEMINI_API_KEY"), timeout=timeout)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        prompt: str,
        model_name: str = "gemini-3.5-flash-lite",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_mime_type: Optional[str] = None,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                error="GEMINI_API_KEY is not configured.",
            )
        t0 = time.perf_counter()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        generation_config: dict = {"temperature": temperature, "maxOutputTokens": max_tokens}
        if response_mime_type:
            generation_config["responseMimeType"] = response_mime_type
        try:
            resp = requests.post(
                url,
                params={"key": self.api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": generation_config,
                },
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                err_msg = f"Gemini HTTP {resp.status_code} for model '{model_name}': {resp.text[:300]}"
                logger.error(err_msg)
                return ProviderResult(
                    provider=self.provider_name,
                    model_name=model_name,
                    text="",
                    latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    error=err_msg,
                )
            data = resp.json()
            elapsed = (time.perf_counter() - t0) * 1000.0
            candidates = data.get("candidates") or []
            text = ""
            if candidates:
                parts = (candidates[0].get("content") or {}).get("parts") or []
                text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
            if not text or not text.strip():
                err_msg = f"Gemini returned an empty response for model '{model_name}'."
                logger.warning(err_msg)
                return ProviderResult(
                    provider=self.provider_name,
                    model_name=model_name,
                    text="",
                    latency_ms=round(elapsed, 2),
                    error=err_msg,
                )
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
            err_msg = f"Gemini request failed for model '{model_name}': {exc}"
            logger.error(err_msg)
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                latency_ms=round(elapsed, 2),
                error=err_msg,
            )
