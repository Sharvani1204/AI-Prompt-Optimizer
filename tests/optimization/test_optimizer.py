from optimization.analysis import analyze_prompt, calculate_prompt_score, detect_weaknesses
from optimization.refinement import PromptOptimizer


def test_bayesian_and_refinement_pipeline():
    prompt = "Explain machine learning."
    analysis = analyze_prompt(prompt)
    score_data = calculate_prompt_score(analysis)
    weaknesses = detect_weaknesses(analysis)

    def evaluator(candidate: str) -> float:
        a = analyze_prompt(candidate)
        return float(calculate_prompt_score(a)["score"])

    optimizer = PromptOptimizer(quality_threshold=70.0, max_iterations=10)
    result = optimizer.optimize(
        prompt=prompt,
        score=float(score_data["score"]),
        weaknesses=weaknesses,
        evaluator=evaluator,
    )
    assert "optimized_prompt" in result
    assert result["optimized_score"] >= result["original_score"]
