"""
llm_rewriter/rewriter.py

Configurable LLM Prompt Rewriter kept strictly separate from deterministic
heuristic scoring in optimization/analysis/.
"""

import json
import logging
from dataclasses import dataclass
from typing import Callable, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class RewriteCandidate:
    prompt: str
    source: str
    rationale: str


def rewrite_prompt_candidates(
    original_prompt: str,
    weaknesses: List[str],
    task: str = "General",
    provider_fn: Optional[Callable[[str], str]] = None,
) -> List[RewriteCandidate]:
    """
    Generate improved prompt candidates using a configurable LLM provider callback.
    Preserves original intent while addressing detected weaknesses.
    Returns an empty list if no live provider_fn is supplied or if the provider fails.
    """
    if not original_prompt or not original_prompt.strip():
        raise ValueError("original_prompt must be a non-empty string.")
    if provider_fn is None:
        return []

    weakness_block = "\n".join(f"- {w}" for w in weaknesses) if weaknesses else "- General clarity and structure"
    meta_prompt = (
        "You are an expert prompt engineer. Rewrite the user's prompt to improve clarity, "
        "context, specificity, constraints, and output format while preserving the original intent "
        "and avoiding unnecessary verbosity.\n"
        f"Intended Task: {task}\n"
        f"Detected Weaknesses:\n{weakness_block}\n\n"
        f"Original Prompt:\n{original_prompt.strip()}\n\n"
        'Return a JSON array of 2 objects with keys "prompt" and "rationale".'
    )

    try:
        raw = provider_fn(meta_prompt)
        parsed = json.loads(raw)
        candidates: List[RewriteCandidate] = []
        if isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, dict) and isinstance(item.get("prompt"), str) and item["prompt"].strip():
                    candidates.append(
                        RewriteCandidate(
                            prompt=item["prompt"].strip(),
                            source="llm_rewriter",
                            rationale=str(item.get("rationale", "LLM rewrite")).strip(),
                        )
                    )
        return candidates
    except Exception as exc:
        logger.warning(f"LLM rewriter failed or returned non-JSON output: {exc}")
        return []
