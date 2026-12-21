import logging
from typing import Any, Callable, Dict, List, Optional
from optimization.analysis import analyze_prompt, calculate_prompt_score, detect_weaknesses
from optimization.bayesian_search.search import run_bayesian_search
from optimization.candidate_generation.generator import generate_candidates
from optimization.llm_rewriter.rewriter import rewrite_prompt_candidates
from .gradient_refinement import gradient_inspired_refinement
from .hyperparameters import MAX_ITERATIONS, QUALITY_THRESHOLD
from .pattern_selector import apply_pattern_and_llm_adaptation, select_prompt_pattern

logger = logging.getLogger(__name__)


class HybridPromptOptimizer:
    """
    Hybrid Optimization Engine:
    1. Threshold check (score >= 70.0 -> optimization not required)
    2. Candidate generation (heuristic + optional LLM rewriter)
    3. Bayesian Search over candidates using Member 1's scoring function
    4. Gradient-inspired textual refinement (iterative heuristic text adjustments)
    5. Final Member 1 re-analysis & honest threshold reporting
    """

    def __init__(
        self,
        quality_threshold: float = QUALITY_THRESHOLD,
        max_iterations: int = MAX_ITERATIONS,
    ):
        self.quality_threshold = float(quality_threshold)
        self.max_iterations = int(max_iterations)

    def optimize(
        self,
        prompt: str,
        task: str = "General",
        llm_provider_fn: Optional[Callable[[str], str]] = None,
        target_llm: str = "Gemini",
    ) -> Dict[str, Any]:
        if not prompt or not prompt.strip():
            raise ValueError("Original prompt cannot be empty.")

        orig_analysis = analyze_prompt(prompt)
        orig_score_data = calculate_prompt_score(orig_analysis)
        orig_score = float(orig_score_data["score"])
        weaknesses = detect_weaknesses(orig_analysis)

        pattern_info = select_prompt_pattern(
            prompt_text=prompt,
            task_category=task,
            weaknesses=weaknesses,
            target_llm=target_llm,
        )
        selected_technique = pattern_info["technique"]
        technique_rationale = pattern_info["rationale"]
        normalized_llm = pattern_info["target_llm"]

        if orig_score >= self.quality_threshold:
            return {
                "original_prompt": prompt,
                "original_score": orig_score,
                "optimized_prompt": prompt,
                "optimized_score": orig_score,
                "improvement": 0.0,
                "optimization_required": False,
                "threshold_met": True,
                "status_message": f"Original prompt already meets quality threshold ({orig_score:.1f} >= {self.quality_threshold:.1f}).",
                "prompting_technique": selected_technique,
                "technique_rationale": technique_rationale,
                "target_llm": normalized_llm,
                "iterations": 0,
                "candidates_tested": 0,
                "optimization_history": [],
                "improved": False,
            }

        def evaluator_fn(candidate_prompt: str) -> float:
            a = analyze_prompt(candidate_prompt)
            return float(calculate_prompt_score(a)["score"])

        # A. Combine pattern-adapted candidate + heuristic candidates + optional LLM rewriter candidates
        candidates = generate_candidates(prompt, weaknesses)
        adapted_candidate = apply_pattern_and_llm_adaptation(
            prompt_text=prompt,
            technique=selected_technique,
            task_category=task,
            target_llm=normalized_llm,
        )
        if adapted_candidate not in candidates:
            candidates.insert(0, adapted_candidate)

        llm_candidates = rewrite_prompt_candidates(
            original_prompt=prompt,
            weaknesses=weaknesses,
            task=task,
            provider_fn=llm_provider_fn,
        )
        for lc in llm_candidates:
            if lc.prompt not in candidates:
                candidates.append(lc.prompt)

        # B. Bayesian Search
        best_candidate, bayesian_score, search_meta = run_bayesian_search(
            candidates=candidates,
            evaluator=evaluator_fn,
            max_iterations=min(10, max(1, self.max_iterations // 2)),
            quality_threshold=self.quality_threshold,
        )

        # C. Gradient-inspired textual refinement
        refined_prompt, refined_score = gradient_inspired_refinement(
            prompt=best_candidate,
            current_score=bayesian_score,
            weaknesses=weaknesses,
            evaluator=evaluator_fn,
            max_iters=min(10, max(1, self.max_iterations // 2)),
            threshold=self.quality_threshold,
        )

        # Retain whichever candidate achieved the higher score
        final_prompt = refined_prompt if refined_score >= bayesian_score else best_candidate

        # D. Final Member 1 re-analysis
        final_analysis = analyze_prompt(final_prompt)
        final_score = float(calculate_prompt_score(final_analysis)["score"])
        improvement = round(final_score - orig_score, 2)
        threshold_met = final_score >= self.quality_threshold

        if threshold_met:
            status_msg = f"Optimization succeeded: score improved from {orig_score:.1f} to {final_score:.1f}."
        else:
            status_msg = f"Optimized score ({final_score:.1f}) remains below quality threshold ({self.quality_threshold:.1f})."

        return {
            "original_prompt": prompt,
            "original_score": orig_score,
            "optimized_prompt": final_prompt,
            "optimized_score": final_score,
            "improvement": improvement,
            "optimization_required": True,
            "threshold_met": threshold_met,
            "status_message": status_msg,
            "prompting_technique": selected_technique,
            "technique_rationale": technique_rationale,
            "target_llm": normalized_llm,
            "iterations": search_meta.get("iterations", 0),
            "candidates_tested": search_meta.get("evaluated_candidates", 0),
            "optimization_history": search_meta.get("history", []),
            "improved": final_score > orig_score,
        }
