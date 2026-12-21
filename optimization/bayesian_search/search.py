import logging
from typing import List, Callable, Tuple, Optional
from skopt import Optimizer
from skopt.space import Categorical

logger = logging.getLogger(__name__)


def run_bayesian_search(
    candidates: List[str],
    evaluator: Optional[Callable[[str], float]],
    max_iterations: int,
    quality_threshold: float,
) -> Tuple[str, float, dict]:
    """
    Explores candidate prompts using Bayesian Search.
    Maps discrete text candidates to categorical indices for scikit-optimize.
    """
    history: List[dict] = []

    if not candidates:
        raise ValueError("Candidate list cannot be empty.")
    if max_iterations < 1:
        raise ValueError("max_iterations must be at least 1.")

    # Remove exact duplicate prompt strings while preserving original order
    unique_candidates = list(dict.fromkeys(candidates))

    if not evaluator:
        logger.warning("No evaluator provided for Bayesian Search. Returning first candidate.")
        return unique_candidates[0], 0.0, {
            "iterations": 0,
            "evaluated_candidates": 0,
            "history": [],
            "status": "no_evaluator",
        }

    num_candidates = len(unique_candidates)
    if num_candidates == 1:
        try:
            score = evaluator(unique_candidates[0])
        except Exception as e:
            logger.error(f"Evaluator callback failed: {e}")
            raise
        history.append({"iteration": 1, "index": 0, "score": score})
        status = "threshold_reached" if score > quality_threshold else "single_candidate_evaluated"
        return unique_candidates[0], score, {
            "iterations": 1,
            "evaluated_candidates": 1,
            "history": history,
            "status": "single_candidate_evaluated",
        }

    # Define categorical search space corresponding to unique candidate indices
    space = [Categorical(list(range(num_candidates)), name="candidate_index")]
    optimizer = Optimizer(dimensions=space, random_state=42)

    best_index = 0
    best_score = -float("inf")
    evaluated_indices = set()
    iters_run = 0
    status = "completed"

    while iters_run < max_iterations and len(evaluated_indices) < num_candidates:
        suggested = optimizer.ask()
        idx = suggested[0]

        # If skopt repeats an already-evaluated index, pick the next unevaluated index without wasting budget
        if idx in evaluated_indices:
            unevaluated = [k for k in range(num_candidates) if k not in evaluated_indices]
            if not unevaluated:
                break
            idx = unevaluated[0]
            suggested = [idx]

        iters_run += 1
        candidate_prompt = unique_candidates[idx]

        try:
            score = evaluator(candidate_prompt)
        except Exception as e:
            logger.error(f"Evaluator callback failed: {e}")
            raise

        evaluated_indices.add(idx)
        history.append({"iteration": iters_run, "index": idx, "score": score})

        # skopt minimizes the objective, so we pass negative score
        optimizer.tell(suggested, -score)

        if score > best_score:
            best_score = score
            best_index = idx

        if best_score > quality_threshold:
            logger.info(f"Quality threshold reached during Bayesian Search at iteration {iters_run}.")
            status = "threshold_reached"
            break

    return unique_candidates[best_index], best_score, {
        "iterations": iters_run,
        "evaluated_candidates": len(evaluated_indices),
        "history": history,
        "status": status,
    }
