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
    assert "remains below quality threshold" in res["status_message"]


def test_simulated_vs_live_provider_distinction():
    with patch.dict("os.environ", {}, clear=True):
        sim_res = generate_llm_response_with_meta("Hello", "gpt-4o", is_optimized=False)
    assert sim_res.is_simulated is True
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
