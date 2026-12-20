import json
from unittest.mock import patch
from optimization.llm_rewriter.rewriter import rewrite_prompt_candidates
from optimization.refinement import HybridPromptOptimizer


def test_threshold_skips_optimization_when_score_ge_70():
    with patch("optimization.refinement.hybrid_optimizer.calculate_prompt_score", return_value={"score": 78.0, "grade": "Good"}):
        opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=6)
        res = opt.optimize("Explain quicksort in detail.")
    assert res["optimization_required"] is False
    assert res["threshold_met"] is True
    assert res["original_score"] == 78.0


def test_hybrid_optimizer_with_mocked_llm_rewriter():
    weak_prompt = "Explain machine learning."

    def mock_llm_provider(meta_prompt: str) -> str:
        return json.dumps([
            {
                "prompt": (
                    "Act as an ML instructor. Explain machine learning for beginners. "
                    "Constraints: Keep under 150 words, avoid jargon. "
                    "Output Format: Return a numbered list with 3 key points."
                ),
                "rationale": "Added role, audience, constraints, and output format.",
            }
        ])

    candidates = rewrite_prompt_candidates(weak_prompt, ["No constraints"], provider_fn=mock_llm_provider)
    assert len(candidates) == 1
    assert candidates[0].source == "llm_rewriter"

    opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=6)
    res = opt.optimize(weak_prompt, task="Education", llm_provider_fn=mock_llm_provider)
    assert res["optimization_required"] is True
    assert res["optimized_score"] >= res["original_score"]
    assert res["candidates_tested"] >= 1
