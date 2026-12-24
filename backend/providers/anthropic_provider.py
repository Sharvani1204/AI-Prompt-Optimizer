import os
import time
from typing import Optional
import requests
from .base import BaseLLMProvider, ProviderResult


class AnthropicProvider(BaseLLMProvider):
    provider_name = "anthropic"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        super().__init__(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"), timeout=timeout)

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        prompt: str,
        model_name: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_mime_type: Optional[str] = None,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                error="ANTHROPIC_API_KEY is not configured.",
            )
        t0 = time.perf_counter()
        try:
            payload: dict = {
                "model": model_name,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
            if not (model_name or "").strip().lower().startswith("claude-sonnet-5"):
                payload["temperature"] = temperature
            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json=payload,
                timeout=self.timeout,
            )
            if resp.status_code in (401, 403):
                return ProviderResult(provider=self.provider_name, model_name=model_name, text="", error="auth_error: Anthropic/Claude API key is invalid or unauthorized (401).")
            if resp.status_code == 429:
                return ProviderResult(provider=self.provider_name, model_name=model_name, text="", error="rate_limit: Anthropic/Claude rate limit or quota exceeded (429).")
            resp.raise_for_status()
            data = resp.json()
            elapsed = (time.perf_counter() - t0) * 1000.0
            blocks = data.get("content") or []
            text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
            usage = data.get("usage") or {}
            in_tok = usage.get("input_tokens")
            out_tok = usage.get("output_tokens")
            tot_tok = (in_tok + out_tok) if (in_tok is not None and out_tok is not None) else None
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text=text,
                is_simulated=False,
                prompt_tokens=in_tok,
                completion_tokens=out_tok,
                total_tokens=tot_tok,
                latency_ms=round(elapsed, 2),
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ProviderResult(
                provider=self.provider_name,
                model_name=model_name,
                text="",
                latency_ms=round(elapsed, 2),
                error=f"Anthropic request failed: {exc}",
            )
