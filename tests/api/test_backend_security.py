import os
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from types import SimpleNamespace
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from backend.schemas import GenerateRequest, OptimizeRequest
from backend.security import _GUEST_RATE_BUCKETS, enforce_guest_rate_limit
from backend.services import generate_llm_response_with_meta
from optimization.refinement import HybridPromptOptimizer


def test_optimize_request_default_threshold_is_70():
    req = OptimizeRequest(prompt="Explain caching.")
    assert req.quality_threshold == 70.0


def test_generate_request_has_no_api_key_field():
    assert "api_key" not in GenerateRequest.model_fields


def test_hybrid_optimizer_reports_below_70_honestly():
    with patch("optimization.refinement.hybrid_optimizer.calculate_prompt_score", return_value={"score": 52.0, "grade": "Weak"}):
        opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=4)
        res = opt.optimize("Explain AI.")
    assert res["optimization_required"] is True
    assert res["threshold_met"] is False
    assert "has not exceeded quality threshold" in res["status_message"]


def test_simulated_vs_live_provider_distinction():
    with patch.dict("os.environ", {}, clear=True):
        sim_res = generate_llm_response_with_meta("Hello", "gpt-4o", is_optimized=False)
    assert sim_res.is_simulated is False
    assert sim_res.error is not None
    assert sim_res.provider == "openai"


def test_guest_rate_limit_enforced():
    _GUEST_RATE_BUCKETS.clear()
    fake_req = SimpleNamespace(client=SimpleNamespace(host="10.0.0.99"))
    for _ in range(10):
        enforce_guest_rate_limit(fake_req, is_authenticated=False)
    with pytest.raises(HTTPException) as exc:
        enforce_guest_rate_limit(fake_req, is_authenticated=False)
    assert exc.value.status_code == 429
    # Authenticated users bypass guest rate limit
    enforce_guest_rate_limit(fake_req, is_authenticated=True)


def test_provider_selection_flows_into_hybrid_optimizer():
    import json
    from backend.providers import get_provider, ProviderResult

    provider = get_provider("gemini-1.5-pro", api_key="test-env-key")
    assert provider.provider_name == "gemini"

    mock_json = json.dumps([
        {
            "prompt": "Act as an expert AI educator. Explain Artificial Intelligence clearly for beginners.",
            "rationale": "Clear role and scope.",
        },
        {
            "prompt": "Act as a CS lecturer. Define AI, its types, and real-world applications.",
            "rationale": "Structured breakdown.",
        },
    ])

    with patch.object(provider, "generate", return_value=ProviderResult(provider="gemini", model_name="gemini-1.5-pro", text=mock_json)):
        opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=6)
        res = opt.optimize(
            "What is AI",
            llm_provider_fn=lambda mp: provider.generate(mp, model_name="gemini-1.5-pro").text,
        )
    assert res["optimization_required"] is True
    assert res["candidates_tested"] >= 1
    assert "AI" in res["optimized_prompt"]
