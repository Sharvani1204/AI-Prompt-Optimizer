import difflib
import logging
from typing import List, Callable, Optional
from .hyperparameters import SIMILARITY_THRESHOLD, LEARNING_RATE

logger = logging.getLogger(__name__)

def text_similarity(text1: str, text2: str) -> float:
    """Calculates similarity between two strings using difflib."""
    return difflib.SequenceMatcher(None, text1, text2).ratio()

def apply_weakness_fix(prompt: str, weakness: str) -> str:
    """Applies a textual refinement based on a specific weakness."""
    weakness_lower = weakness.lower()
    refined = prompt
    
    if "context" in weakness_lower:
        refined += "\n[Context: Provide sufficient background information to support the explanation.]"
    elif "specificity" in weakness_lower:
        refined += "\n[Specificity: Ensure the explanation is highly detailed and specific, avoiding generalizations.]"
    elif "format" in weakness_lower:
        refined += "\n[Format: Structure the output using clear headings, bullet points, or numbered lists.]"
    elif "constraint" in weakness_lower:
        refined += "\n[Constraints: Keep the response concise, factual, and strictly aligned with the prompt.]"
    elif "instruction" in weakness_lower or "unclear" in weakness_lower:
        refined = f"Please follow these instructions carefully:\n{prompt}"
    else:
        refined += f"\n[Improvement target: Address {weakness}]"
        
    return refined

def generate_candidates(prompt: str, weaknesses: List[str]) -> List[str]:
    """Generates multiple candidate prompts based on identified weaknesses."""
    candidates = [prompt] # Base candidate
    
    # Generate one candidate addressing each weakness individually
    for weakness in weaknesses:
        candidate = apply_weakness_fix(prompt, weakness)
        candidates.append(candidate)
        
    # Generate one candidate addressing ALL weaknesses (The 'kitchen sink' approach)
    all_fixes_prompt = prompt
    for weakness in weaknesses:
        all_fixes_prompt = apply_weakness_fix(all_fixes_prompt, weakness)
    candidates.append(all_fixes_prompt)
    
    # Filter out near-duplicates
    unique_candidates = []
    for c in candidates:
        if not any(text_similarity(c, existing) > SIMILARITY_THRESHOLD for existing in unique_candidates):
            unique_candidates.append(c)
            
    logger.info(f"Generated {len(unique_candidates)} unique candidates.")
    return unique_candidates

def gradient_inspired_refinement(
    prompt: str, 
    current_score: float, 
    weaknesses: List[str], 
    evaluator: Optional[Callable[[str], float]],
    max_iters: int,
    threshold: float
) -> tuple[str, float]:
    """
    Iteratively refines the prompt based on score improvements.
    Simulates a 'gradient step' by textually adjusting the prompt and retaining it only if the score improves.
    """
    if not evaluator:
        logger.warning("No evaluator provided; skipping objective gradient refinement.")
        # Apply a basic refinement and return without evaluated score
        best_prompt = apply_weakness_fix(prompt, weaknesses[0] if weaknesses else "general improvement")
        return best_prompt, current_score

    best_prompt = prompt
    best_score = current_score
    
    for i in range(max_iters):
        if best_score >= threshold:
            logger.info(f"Refinement threshold met at iteration {i}.")
            break
            
        # Select a weakness to focus on for this "step"
        focus_weakness = weaknesses[i % len(weaknesses)] if weaknesses else "structure"
        test_prompt = apply_weakness_fix(best_prompt, focus_weakness)
        
        try:
            test_score = evaluator(test_prompt)
        except Exception as e:
            logger.error(f"Evaluator failed during refinement: {e}")
            break
            
        # "Gradient update": Accept if the score improved
        if test_score > best_score + (LEARNING_RATE * 10): # Learning rate acts as a minimum improvement barrier
            best_prompt = test_prompt
            best_score = test_score
            logger.info(f"Refinement iter {i}: Score improved to {best_score}")
        else:
            logger.info(f"Refinement iter {i}: No significant improvement.")
            
    return best_prompt, best_score