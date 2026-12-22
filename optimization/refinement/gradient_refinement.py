import logging
from typing import List, Callable, Optional
from optimization.analysis import analyze_prompt, detect_weaknesses
from optimization.candidate_generation.generator import apply_weakness_fix

logger = logging.getLogger(__name__)


def gradient_inspired_refinement(
    prompt: str,
    current_score: float,
    weaknesses: List[str],
    evaluator: Optional[Callable[[str], float]],
    max_iters: int,
    threshold: float,
) -> tuple[str, float]:
    """
    Iteratively refines the prompt based on score improvements.
    Simulates a 'gradient step' by textually adjusting the prompt and retaining it only if the score improves.
    """
    if not evaluator:
        logger.warning("No evaluator provided; skipping objective gradient refinement.")
        return prompt, current_score

    best_prompt = prompt
    best_score = current_score

    for i in range(max_iters):
        if best_score > threshold:
            logger.info(f"Refinement threshold met at iteration {i}.")
            break

        try:
            current_analysis = analyze_prompt(best_prompt)
            current_weaknesses = detect_weaknesses(current_analysis)
        except Exception as e:
            logger.warning(f"Failed to re-analyze prompt weaknesses at iteration {i}: {e}")
            current_weaknesses = []

        active_weaknesses = current_weaknesses if current_weaknesses else (weaknesses or ["structure"])
        improved_in_round = False
        for focus_weakness in active_weaknesses:
            if best_score > threshold:
                break
            test_prompt = apply_weakness_fix(best_prompt, focus_weakness)
            if test_prompt == best_prompt:
                continue

            try:
                test_score = evaluator(test_prompt)
            except Exception as e:
                logger.error(f"Evaluator failed during refinement: {e}")
                return best_prompt, best_score

            if test_score > best_score:
                best_prompt = test_prompt
                best_score = test_score
                improved_in_round = True
                logger.info(f"Refinement iter {i} ({focus_weakness[:24]}): Score improved to {best_score}")

        if not improved_in_round:
            logger.info(f"Refinement iter {i}: No further improvement.")
            break

    return best_prompt, best_score
