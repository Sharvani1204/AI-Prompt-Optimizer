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


def _parse_json_candidates(raw: str):
    """Parse a JSON array or {"candidates": [...]} object using safe raw_decode scanning."""
    cleaned = _strip_json_fences(raw)
    if not cleaned:
        raise ValueError("empty")

    decoder = json.JSONDecoder()
    # 1. Try direct strict parse first
    try:
        return decoder.decode(cleaned)
    except json.JSONDecodeError:
        pass

    # 2. Scan each '[' or '{' offset with raw_decode to avoid greedy bracket capture
    last_err: Optional[Exception] = None
    for idx, ch in enumerate(cleaned):
        if ch not in ("[", "{"):
            continue
        try:
            obj, _ = decoder.raw_decode(cleaned, idx)
            if isinstance(obj, list) and any(
                isinstance(x, dict) and isinstance(x.get("prompt"), str) and x["prompt"].strip()
                for x in obj
            ):
                return obj
            if isinstance(obj, dict) and isinstance(obj.get("candidates"), list) and any(
                isinstance(x, dict) and isinstance(x.get("prompt"), str) and x["prompt"].strip()
                for x in obj["candidates"]
            ):
                return obj
        except json.JSONDecodeError as exc:
            last_err = exc
            continue

    stripped_end = cleaned.rstrip()
    if stripped_end.startswith(("[", "{")) and not stripped_end.endswith(("]", "}")):
        raise ValueError("truncated") from last_err
    raise ValueError("malformed_json") from last_err


def rewrite_prompt_candidates(
    original_prompt: str,
    weaknesses: List[str],
    task: str = "General",
    provider_fn: Optional[Callable[[str], str]] = None,
    prompting_technique: str = "Zero-Shot",
    target_llm: Optional[str] = None,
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

    technique = (prompting_technique or "Zero-Shot").strip()
    tech_low = technique.lower()
    if "few" in tech_low:
        technique_guidance = (
            "Include 2 relevant, task-specific input/output examples directly inside each rewritten prompt "
            "to guide formatting and consistency."
        )
    elif "chain" in tech_low or "cot" in tech_low:
        technique_guidance = (
            "Include concise, verifiable step-by-step reasoning instructions where appropriate. "
            "Do not request disclosure of private internal reasoning."
        )
    else:
        technique_guidance = (
            "Generate complete, structured instructions without adding any demonstration or input/output examples."
        )

    target_llm_line = f"Target LLM: {target_llm.strip()}\n" if target_llm and target_llm.strip() else ""
    weakness_block = "\n".join(f"- {w}" for w in weaknesses) if weaknesses else "- General clarity and structure"
    meta_prompt = (
        "You are an expert prompt engineer. Rewrite the user's prompt into TWO meaningfully different, "
        "complete, ready-to-use instructions that can be copied and submitted directly to an LLM.\n"
        "Requirements:\n"
        "- Begin with an appropriate role instruction (e.g., 'Act as an expert...') when suitable for the task.\n"
        "- Preserve the user's exact original intent without inventing unrelated requirements.\n"
        "- Add clear instructions, relevant context, specificity, constraints, and output format.\n"
        "- NEVER include bracketed diagnostic tags such as [Context], [Format], [Specificity], or [Constraints].\n"
        f"Selected Prompting Technique: {technique}\n"
        f"- Technique Instruction: {technique_guidance}\n"
        f"{target_llm_line}"
        f"Target Role / Intended Task: {task}\n"
        f"- Tailor the rewritten prompt's persona/role to '{task}' (e.g., 'Act as an expert {task}...' when suitable).\n"
        f"Detected Weaknesses:\n{weakness_block}\n\n"
        f"Original Prompt:\n{original_prompt.strip()}\n\n"
        'Return ONLY a valid JSON array of 2 objects, each with keys "prompt" and "rationale".'
    )

    try:
        raw = provider_fn(meta_prompt)
    except (RuntimeError, TimeoutError, ConnectionError) as exc:
        logger.warning(f"LLM rewriter provider call failed: {type(exc).__name__}")
        return []
    try:
        parsed = _parse_json_candidates(raw or "")
        items = None
        if isinstance(parsed, list):
            items = parsed
        elif isinstance(parsed, dict) and isinstance(parsed.get("candidates"), list):
            items = parsed["candidates"]
        else:
            logger.warning(f"LLM rewriter returned unsupported JSON structure (length={len(raw or '')})")
            return []

        candidates: List[RewriteCandidate] = []
        seen_prompts: set[str] = set()
        for item in items[:2]:
            if isinstance(item, dict) and isinstance(item.get("prompt"), str) and item["prompt"].strip():
                p_text = item["prompt"].strip()
                if p_text in seen_prompts:
                    continue
                seen_prompts.add(p_text)
                candidates.append(
                    RewriteCandidate(
                        prompt=p_text,
                        source="llm_rewriter",
                        rationale=str(item.get("rationale", "LLM rewrite")).strip(),
                    )
                )
        return candidates
    except Exception as exc:
        logger.warning(f"LLM rewriter parse failed (length={len(raw or '')}, category={exc})")
        return []
