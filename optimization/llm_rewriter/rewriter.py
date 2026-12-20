"""
llm_rewriter/rewriter.py

Configurable LLM Prompt Rewriter kept strictly separate from deterministic
heuristic scoring in optimization/analysis/.
"""

import json
import logging
import re
from dataclasses import dataclass
from typing import Callable, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class RewriteCandidate:
    prompt: str
    source: str
    rationale: str


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return cleaned


def rewrite_prompt_candidates(
    original_prompt: str,
    weaknesses: List[str],
    task: str = "General",
    provider_fn: Optional[Callable[[str], str]] = None,
) -> List[RewriteCandidate]:
    """
    Generate two meaningfully different, complete, ready-to-use prompt candidates
    using a configurable LLM provider callback.
    Preserves original intent without bracketed diagnostic tags.
    """
    if not original_prompt or not original_prompt.strip():
        raise ValueError("original_prompt must be a non-empty string.")
    if provider_fn is None:
        return []

    weakness_block = "\n".join(f"- {w}" for w in weaknesses) if weaknesses else "- General clarity and structure"
    meta_prompt = (
        "You are an expert prompt engineer. Rewrite the user's prompt into TWO meaningfully different, "
        "complete, ready-to-use instructions that can be copied and submitted directly to an LLM.\n"
        "Requirements:\n"
        "- Begin with an appropriate role instruction (e.g., 'Act as an expert...') when suitable for the task.\n"
        "- Preserve the user's exact original intent without inventing unrelated requirements.\n"
        "- Add clear instructions, relevant context, specificity, constraints, and output format.\n"
        "- NEVER include bracketed diagnostic tags such as [Context], [Format], [Specificity], or [Constraints].\n"
        f"Target Role / Intended Task: {task}\n"
        f"- Tailor the rewritten prompt's persona/role to '{task}' (e.g., 'Act as an expert {task}...' when suitable).\n"
        f"Detected Weaknesses:\n{weakness_block}\n\n"
        f"Original Prompt:\n{original_prompt.strip()}\n\n"
        'Return ONLY a valid JSON array of 2 objects, each with keys "prompt" and "rationale".'
    )

    try:
        raw = provider_fn(meta_prompt)
        parsed = json.loads(_strip_json_fences(raw))
        candidates: List[RewriteCandidate] = []
        if isinstance(parsed, list):
            for item in parsed[:2]:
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
