import difflib
import logging
from typing import List
from optimization.refinement.hyperparameters import SIMILARITY_THRESHOLD

logger = logging.getLogger(__name__)


def text_similarity(text1: str, text2: str) -> float:
    """Calculates similarity between two strings using difflib."""
    return difflib.SequenceMatcher(None, text1, text2).ratio()


def _infer_role_prefix(prompt: str) -> str:
    low = prompt.lower()
    if any(k in low for k in ("code", "python", "function", "bug", "sql", "api", "algorithm")):
        return "Act as a senior software engineer."
    if any(k in low for k in ("data", "dataset", "csv", "json", "metric", "chart")):
        return "Act as a senior data analyst."
    if any(k in low for k in ("explain", "what is", "how does", "teach", "learn", "beginner")):
        return "Act as an expert educator."
    return "Act as a knowledgeable subject-matter specialist."


def apply_weakness_fix(prompt: str, weakness: str) -> str:
    """Applies a natural, ready-to-use textual improvement without bracketed tags."""
    weakness_lower = weakness.lower()
    refined = prompt.strip()

    if "context" in weakness_lower:
        role = _infer_role_prefix(refined)
        if not refined.lower().startswith("act as"):
            refined = f"{role}\n\nContext: Provide a clear, beginner-friendly explanation.\n\n{refined}"
    elif "specificity" in weakness_lower:
        refined += (
            "\n\nInclude the following:\n"
            "1. Core definition and key concepts.\n"
            "2. How it works in practice.\n"
            "3. Major types or categories.\n"
            "4. Real-world applications, advantages, and limitations."
        )
    elif "format" in weakness_lower:
        refined += "\n\nOrganize the response using clear headings, numbered points, and bullet points."
    elif "constraint" in weakness_lower:
        refined += "\n\nUse accurate information, explain technical terms simply, and avoid unnecessary jargon."
    elif "example" in weakness_lower:
        refined += "\n\nProvide simple, practical examples to illustrate key points."
    elif "instruction" in weakness_lower or "unclear" in weakness_lower or "intent" in weakness_lower:
        role = _infer_role_prefix(refined)
        if not refined.lower().startswith("act as"):
            refined = f"{role}\n\nExplain the following clearly and thoroughly:\n{refined}"
    else:
        refined += "\n\nEnsure the response is well-structured, accurate, and directly addresses the request."

    return refined


def generate_candidates(prompt: str, weaknesses: List[str]) -> List[str]:
    """Generates complete, ready-to-use candidate prompts based on identified weaknesses."""
    candidates = [prompt.strip()]

    for weakness in weaknesses:
        candidate = apply_weakness_fix(prompt, weakness)
        candidates.append(candidate)

    all_fixes_prompt = prompt.strip()
    for weakness in weaknesses:
        all_fixes_prompt = apply_weakness_fix(all_fixes_prompt, weakness)
    candidates.append(all_fixes_prompt)

    unique_candidates = []
    for c in candidates:
        if not any(text_similarity(c, existing) > SIMILARITY_THRESHOLD for existing in unique_candidates):
            unique_candidates.append(c)

    logger.info(f"Generated {len(unique_candidates)} unique candidates.")
    return unique_candidates
