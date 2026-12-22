import json
from optimization.refinement.hybrid_optimizer import HybridPromptOptimizer, preserves_intent


def test_preserves_intent_rejects_invented_audience():
    orig = "What is Machine Learning? Cover the important topics only. It must be a quick recap."
    bad = (
        "Act as an expert ML Engineer. Deliver a rapid-fire technical summary defining Machine Learning "
        "for a peer engineer."
    )
    assert preserves_intent(orig, bad) is False


def test_preserves_intent_allows_instructional_role():
    orig = "What is Machine Learning? Cover the important topics only. It must be a quick recap."
    good = "Act as an expert educator. Provide a quick recap of Machine Learning covering important topics only."
    assert preserves_intent(orig, good) is True


def test_preserves_intent_rejects_contradictory_length():
    orig = "What is Machine Learning? It must be a quick recap."
    bad = "Write an exhaustive, lengthy treatise on Machine Learning."
    assert preserves_intent(orig, bad) is False


def test_preserves_intent_rejects_unrelated_subject():
    orig = "What is Machine Learning? It must be a quick recap."
    bad = "Explain medieval European architecture."
    assert preserves_intent(orig, bad) is False


def test_preserves_intent_allows_valid_paraphrasing():
    orig = "What is Machine Learning? Cover the important topics only."
    good = "Summarize the core machine learning concepts clearly."
    assert preserves_intent(orig, good) is True


def test_optimizer_falls_back_when_llm_candidate_violates_intent():
    orig = "What is Machine Learning? Cover the important topics only. It must be a quick recap."
    bad_llm = "Define Machine Learning for a peer engineer with an exhaustive 2000-word breakdown."
    opt = HybridPromptOptimizer(quality_threshold=70.0, max_iterations=4)
    res = opt.optimize(
        orig,
        task="General",
        llm_provider_fn=lambda _: json.dumps([{"prompt": bad_llm, "rationale": "r"}]),
        target_llm="Gemini",
    )
    assert "for a peer engineer" not in res["optimized_prompt"].lower()
