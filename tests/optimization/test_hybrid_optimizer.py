import json
from unittest.mock import patch
from optimization.llm_rewriter.rewriter import rewrite_prompt_candidates
from optimization.refinement import HybridPromptOptimizer, QUALITY_THRESHOLD


def test_quality_threshold_is_70():
    assert QUALITY_THRESHOLD == 70.0


def test_threshold_skips_optimization_when_score_ge_70():
    with patch("optimization.refinement.hybrid_optimizer.calculate_prompt_score", return_value={"score": 78.0, "grade": "Good"}):
        opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=6)
        res = opt.optimize("Explain quicksort in detail.")
    assert res["optimization_required"] is False
    assert res["threshold_met"] is True
    assert res["original_score"] == 78.0


def test_what_is_ai_produces_complete_prompt_without_bracketed_tags():
    opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=8)
    res = opt.optimize("What is AI")
    out = res["optimized_prompt"]
    assert res["optimization_required"] is True
    assert res["optimized_score"] > res["original_score"]
    assert "Act as" in out
    assert "AI" in out
    for tag in ("[Context:", "[Format:", "[Specificity:", "[Constraints:", "[Improvement target:"):
        assert tag not in out


def test_llm_rewriter_generates_two_candidates_and_handles_invalid_json():
    def valid_provider(_: str) -> str:
        return json.dumps([
            {
                "prompt": "Act as an expert AI educator. Explain Artificial Intelligence clearly for beginners.",
                "rationale": "Beginner-friendly role and clarity.",
            },
            {
                "prompt": "Act as a computer science lecturer. Define AI, its types, and real-world applications.",
                "rationale": "Structured academic scope.",
            },
        ])

    cands = rewrite_prompt_candidates("What is AI", ["No context"], provider_fn=valid_provider)
    assert len(cands) == 2

    def invalid_provider(_: str) -> str:
        return "not valid json"

    assert rewrite_prompt_candidates("What is AI", ["No context"], provider_fn=invalid_provider) == []

    def failing_provider(_: str) -> str:
        raise RuntimeError("Provider timeout")

    assert rewrite_prompt_candidates("What is AI", ["No context"], provider_fn=failing_provider) == []


def test_lower_scoring_refinement_never_replaces_better_candidate():
    opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=6)
    with patch(
        "optimization.refinement.hybrid_optimizer.run_bayesian_search",
        return_value=("Better Bayesian Candidate", 82.0, {"iterations": 2, "evaluated_candidates": 2, "history": []}),
    ), patch(
        "optimization.refinement.hybrid_optimizer.gradient_inspired_refinement",
        return_value=("Worse Refined Candidate", 60.0),
    ):
        res = opt.optimize("What is AI")
    assert res["optimized_prompt"] == "Better Bayesian Candidate"
