import logging
import numpy as np
from typing import List, Callable, Tuple, Optional
from skopt import Optimizer
from skopt.space import Categorical

logger = logging.getLogger(__name__)

def run_bayesian_search(
    candidates: List[str], 
    evaluator: Optional[Callable[[str], float]], 
    max_iterations: int, 
    quality_threshold: float
) -> Tuple[str, float, dict]:
    """
    Explores candidate prompts using Bayesian Search.
    Maps discrete text candidates to categorical indices for scikit-optimize.
    """
    history = []
    
    if not candidates:
        raise ValueError("Candidate list cannot be empty.")
        
    if not evaluator:
        logger.warning("No evaluator provided for Bayesian Search. Returning first candidate.")
        return candidates[0], 0.0, {"iterations": 0, "status": "no_evaluator"}

    num_candidates = len(candidates)
    if num_candidates == 1:
        score = evaluator(candidates[0])
        return candidates[0], score, {"iterations": 1, "status": "single_candidate_evaluated"}

    # Define categorical search space corresponding to candidate indices
    space = [Categorical(list(range(num_candidates)), name='candidate_index')]
    optimizer = Optimizer(dimensions=space, random_state=42)
    
    best_index = 0
    best_score = -float('inf')
    evaluated_indices = set()
    
    iters_run = 0
    for i in range(max_iterations):
        iters_run += 1
        
        # Ask optimizer for the next index to evaluate
        suggested = optimizer.ask()
        idx = suggested[0]
        
        # Avoid redundant external evaluations if we've already scored this exact candidate index
        if idx in evaluated_indices:
            # Tell the optimizer the known score again to update its surrogate model, but don't re-run the expensive evaluator
            known_score = next(item['score'] for item in history if item['index'] == idx)
            optimizer.tell(suggested, -known_score) # skopt minimizes, so we negate the score
            continue
            
        candidate_prompt = candidates[idx]
        
        try:
            score = evaluator(candidate_prompt)
        except Exception as e:
            logger.error(f"Evaluator callback failed: {e}")
            score = 0.0

        evaluated_indices.add(idx)
        history.append({"iteration": iters_run, "index": idx, "score": score})
        
        # skopt minimizes the objective, so we pass negative score
        optimizer.tell(suggested, -score)
        
        if score > best_score:
            best_score = score
            best_index = idx
            
        if best_score >= quality_threshold:
            logger.info(f"Quality threshold reached during Bayesian Search at iteration {iters_run}.")
            break

    return candidates[best_index], best_score, {
        "iterations": iters_run,
        "evaluated_candidates": len(evaluated_indices),
        "history": history
    }