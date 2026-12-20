import logging
from typing import List, Callable, Optional
from optimization.candidate_generation.generator import apply_weakness_fix
from .hyperparameters import LEARNING_RATE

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
        best_prompt = apply_weakness_fix(prompt, weaknesses[0] if weaknesses else "general improvement")
        return best_prompt, current_score

    best_prompt = prompt
    best_score = current_score

    for i in range(max_iters):
        if best_score >= threshold:
            logger.info(f"Refinement threshold met at iteration {i}.")
            break

        focus_weakness = weaknesses[i % len(weaknesses)] if weaknesses else "structure"
        test_prompt = apply_weakness_fix(best_prompt, focus_weakness)

        try:
            test_score = evaluator(test_prompt)
        except Exception as e:
            logger.error(f"Evaluator failed during refinement: {e}")
            break

        if test_score > best_score + (LEARNING_RATE * 10):
            best_prompt = test_prompt
            best_score = test_score
            logger.info(f"Refinement iter {i}: Score improved to {best_score}")
        else:
            logger.info(f"Refinement iter {i}: No significant improvement.")

    return best_prompt, best_score
