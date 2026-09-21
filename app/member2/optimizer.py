import logging
from typing import List, Callable, Optional, Dict, Any
from .hyperparameters import QUALITY_THRESHOLD, MAX_ITERATIONS
from .refinement import generate_candidates, gradient_inspired_refinement
from .bayesian_search import run_bayesian_search

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PromptOptimizer:
    """
    Main orchestration engine for prompt optimization using Bayesian Search 
    and Gradient-Inspired text refinement.
    """
    
    def __init__(self, 
                 quality_threshold: float = QUALITY_THRESHOLD, 
                 max_iterations: int = MAX_ITERATIONS):
        self.quality_threshold = quality_threshold
        self.max_iterations = max_iterations

    def select_prompting_technique(self, prompt: str) -> str:
        """Rule-based selection of optimal prompting technique."""
        prompt_lower = prompt.lower()
        if any(word in prompt_lower for word in ["step by step", "reason", "logic", "calculate", "solve"]):
            return "Chain-of-Thought"
        elif any(word in prompt_lower for word in ["example", "classify like", "similar to"]):
            return "Few-Shot"
        else:
            return "Zero-Shot"

    def optimize(
        self, 
        prompt: str, 
        score: float, 
        weaknesses: List[str], 
        evaluator: Optional[Callable[[str], float]] = None
    ) -> Dict[str, Any]:
        """
        Executes the full optimization pipeline.
        """
        if not prompt:
            raise ValueError("Original prompt cannot be empty.")
            
        logger.info("Starting Prompt Optimization Pipeline...")
        
        # 1. Candidate Generation
        candidates = generate_candidates(prompt, weaknesses)
        
        # 2. Bayesian Search
        best_candidate, bayesian_score, search_meta = run_bayesian_search(
            candidates=candidates,
            evaluator=evaluator,
            max_iterations=min(10, self.max_iterations // 2),
            quality_threshold=self.quality_threshold
        )
        
        current_best_score = bayesian_score if evaluator else score
        
        # 3. Gradient-Inspired Refinement
        refined_prompt, final_score = gradient_inspired_refinement(
            prompt=best_candidate,
            current_score=current_best_score,
            weaknesses=weaknesses,
            evaluator=evaluator,
            max_iters=min(10, self.max_iterations // 2),
            threshold=self.quality_threshold
        )
        
        # 4. Technique Selection
        technique = self.select_prompting_technique(refined_prompt)
        
        # 5. Result Construction
        result = {
            "original_prompt": prompt,
            "original_score": score,
            "optimized_prompt": refined_prompt,
            "optimized_score": final_score if evaluator else None,
            "prompting_technique": technique,
            "iterations": search_meta.get("iterations", 0),
            "candidates_tested": search_meta.get("evaluated_candidates", 0),
            "optimization_history": search_meta.get("history", []),
            "improved": (final_score > score) if evaluator else False
        }
        
        logger.info("Optimization complete.")
        return result