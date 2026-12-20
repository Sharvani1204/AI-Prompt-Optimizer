import difflib
import logging
from typing import List
from optimization.refinement.hyperparameters import SIMILARITY_THRESHOLD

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
    candidates = [prompt]

    for weakness in weaknesses:
        candidate = apply_weakness_fix(prompt, weakness)
        candidates.append(candidate)

    all_fixes_prompt = prompt
    for weakness in weaknesses:
        all_fixes_prompt = apply_weakness_fix(all_fixes_prompt, weakness)
    candidates.append(all_fixes_prompt)

    unique_candidates = []
    for c in candidates:
        if not any(text_similarity(c, existing) > SIMILARITY_THRESHOLD for existing in unique_candidates):
            unique_candidates.append(c)

    logger.info(f"Generated {len(unique_candidates)} unique candidates.")
    return unique_candidates
