import difflib
import logging
from typing import List
from optimization.refinement.hyperparameters import SIMILARITY_THRESHOLD

logger = logging.getLogger(__name__)


def text_similarity(text1: str, text2: str) -> float:
    """Calculates similarity between two strings using difflib."""
    return difflib.SequenceMatcher(None, text1, text2).ratio()


def _infer_task_category(prompt: str) -> str:
    low = prompt.lower()
    explicit_writing_phrases = (
        "draft an email",
        "write an email",
        "compose an email",
        "draft a letter",
        "write a letter",
        "draft a memo",
        "write a memo",
        "write a message",
        "draft a message",
        "compose a message",
        "prepare a proposal",
        "write a proposal",
        "draft a proposal",
        "create an announcement",
        "write an announcement",
        "draft an announcement",
    )
    if any(p in low for p in explicit_writing_phrases) or any(
        k in low for k in ("email", "letter", "memo", "announcement", "proposal")
    ):
        return "writing"
    if any(k in low for k in ("code", "python", "function", "bug", "debug", "sql", "api", "algorithm", "script")):
        return "coding"
    if any(k in low for k in ("data", "dataset", "csv", "json", "metric", "chart", "analyze", "analysis", "report")):
        return "data"
    if any(k in low for k in ("explain", "what is", "how does", "teach", "learn", "tutorial", "overview")):
        return "education"
    return "general"


def _infer_role_prefix(prompt: str) -> str:
    category = _infer_task_category(prompt)
    if category == "coding":
        return "Act as a senior software engineer."
    if category == "data":
        return "Act as a senior data analyst."
    if category == "education":
        return "Act as an expert educator."
    if category == "writing":
        return "Act as an experienced professional writer."
    return "Act as a knowledgeable subject-matter specialist."


def _has_explicit_audience_or_role(prompt: str) -> bool:
    low = prompt.lower()
    return any(
        marker in low
        for marker in (
            "act as",
            "you are",
            "for expert",
            "for an expert",
            "for senior",
            "for beginner",
            "for beginners",
            "for a beginner",
            "beginner-friendly",
            "beginner level",
            "for intermediate",
            "for an intermediate",
            "for executive",
            "for student",
            "target audience",
            "audience:",
            "audience",
            "as a ",
            "as an ",
        )
    )


def _append_unique(prompt: str, addition: str) -> str:
    norm_add = " ".join(addition.strip().lower().split())
    if not norm_add:
        return prompt
    existing_norm = " ".join(prompt.lower().split())
    if norm_add in existing_norm:
        return prompt
    return f"{prompt}\n\n{addition.strip()}"


def apply_weakness_fix(prompt: str, weakness: str) -> str:
    """Applies a natural, task-relevant textual improvement without bracketed tags or duplicates."""
    weakness_lower = (weakness or "").lower()
    refined = prompt.strip()
    category = _infer_task_category(refined)

    if "clarity" in weakness_lower:
        refined = _append_unique(
            refined,
            "State the task using direct, unambiguous language; clarify any vague references "
            "and expected deliverables while preserving the original intent.",
        )
    elif "context" in weakness_lower:
        if not _has_explicit_audience_or_role(refined):
            role = _infer_role_prefix(refined)
            refined = f"{role}\n\nContext: Tailor the response to the intended task and domain.\n\n{refined}"
    elif "specificity" in weakness_lower:
        if category == "coding":
            addition = (
                "Include the following:\n"
                "1. Working, idiomatic implementation.\n"
                "2. Key edge cases and error handling.\n"
                "3. Brief explanation of time/space complexity or trade-offs."
            )
        elif category == "data":
            addition = (
                "Include the following:\n"
                "1. Scope, assumptions, and key metrics to inspect.\n"
                "2. Clear findings or structured output schema.\n"
                "3. Actionable takeaways supported by the data."
            )
        elif category == "writing":
            addition = (
                "Include the following:\n"
                "1. Clear purpose and key message.\n"
                "2. Appropriate professional tone and concise length.\n"
                "3. A clear closing or next step."
            )
        elif category == "education":
            addition = (
                "Include the following:\n"
                "1. Core definition and key concepts.\n"
                "2. How it works in practice.\n"
                "3. Real-world applications and limitations."
            )
        else:
            addition = (
                "Specify the key scope, important details to cover, and expected depth "
                "so the response directly satisfies the request."
            )
        refined = _append_unique(refined, addition)
    elif "example" in weakness_lower:
        refined = _append_unique(
            refined,
            "Provide concise, practical examples to illustrate key points.",
        )
    elif "format" in weakness_lower:
        refined = _append_unique(
            refined,
            "Organize the response using clear headings, numbered points, and bullet points.",
        )
    elif "constraint" in weakness_lower:
        refined = _append_unique(
            refined,
            "Keep the response accurate, concise, and free of unsupported claims or unnecessary filler.",
        )
    elif "instruction" in weakness_lower or "unclear" in weakness_lower or "intent" in weakness_lower:
        if not refined.lower().startswith("act as"):
            role = _infer_role_prefix(refined)
            refined = f"{role}\n\nAddress the following clearly and directly:\n{refined}"
        elif "address the following clearly and directly:" not in refined.lower():
            refined = _append_unique(refined, "State the final answer or deliverable clearly and directly.")
    else:
        refined = _append_unique(
            refined,
            "Ensure the response is well-structured, accurate, and directly addresses the request.",
        )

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

    unique_candidates: List[str] = []
    seen_exact: set[str] = set()
    for c in candidates:
        if c in seen_exact:
            continue
        if unique_candidates:
            # Always keep distinct single-weakness fixes on long prompts; compare non-original candidates against each other
            others = unique_candidates[1:]
            if any(text_similarity(c, existing) > SIMILARITY_THRESHOLD for existing in others):
                continue
        seen_exact.add(c)
        unique_candidates.append(c)

    logger.info(f"Generated {len(unique_candidates)} unique candidates.")
    return unique_candidates
