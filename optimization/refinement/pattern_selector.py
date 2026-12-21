"""
optimization/refinement/pattern_selector.py

Deterministic adaptive prompting technique selector and Target LLM formatter:
- Zero-Shot (Structured): Simple factual lookups, direct rewrites, concise summaries.
- Few-Shot: Extraction, classification, formatting-strict, or JSON/schema transformations.
- Chain-of-Thought (CoT): Multi-step reasoning, math/logic, coding/debugging, planning, analysis.
"""

import re
from typing import Any, Dict, List


_FEW_SHOT_RE = re.compile(
    r"\b(extract|json|schema|csv|yaml|xml|classify|classification|categorize|label|sentiment|"
    r"format|convert|transform|parse|tag|tone|style|rewrite as|table|key[- ]value|regex)\b",
    re.IGNORECASE,
)
_COT_RE = re.compile(
    r"\b(debug|prove|proof|time complexity|space complexity|algorithm|analyze|analyse|compare|"
    r"evaluate|plan|strategy|design|architect|reason|step[- ]by[- ]step|why|how does|trade[- ]off|"
    r"calculate|solve|derive|equation|math|logic|optimize|refactor|troubleshoot|diagnose)\b",
    re.IGNORECASE,
)


def _normalize_llm(target_llm: str) -> str:
    low = (target_llm or "Gemini").lower()
    if "claude" in low or "anthropic" in low:
        return "Claude"
    if "gpt" in low or "openai" in low:
        return "GPT"
    if "llama" in low or "groq" in low:
        return "Llama"
    return "Gemini"


def select_prompt_pattern(
    prompt_text: str,
    task_category: str = "General",
    weaknesses: List[str] | None = None,
    target_llm: str = "Gemini",
) -> Dict[str, Any]:
    """Select the most suitable prompting technique and return a 1-line rationale."""
    text = (prompt_text or "").strip()
    task_low = (task_category or "General").lower()
    llm = _normalize_llm(target_llm)
    weakness_text = " ".join(weaknesses or []).lower()

    if _COT_RE.search(text) or any(k in task_low for k in ("coding", "data analysis", "math", "logic", "debug")):
        return {
            "technique": "Chain-of-Thought",
            "rationale": f"Multi-step reasoning or technical analysis detected; explicit step-by-step instructions improve {llm} accuracy.",
            "target_llm": llm,
        }

    if _FEW_SHOT_RE.search(text) or "examples" in weakness_text and any(
        w in text.lower() for w in ("json", "format", "list", "table", "extract", "classify")
    ):
        return {
            "technique": "Few-Shot",
            "rationale": f"Structured extraction, classification, or strict formatting detected; in-context examples improve {llm} consistency.",
            "target_llm": llm,
        }

    return {
        "technique": "Zero-Shot",
        "rationale": f"Direct single-step query; structured zero-shot framing keeps {llm} output concise and accurate.",
        "target_llm": llm,
    }


def _synthesize_examples(task_category: str) -> str:
    task_low = (task_category or "General").lower()
    if "json" in task_low or "extract" in task_low or "data" in task_low:
        return (
            'Example 1:\nInput: "Alice Chen, Lead Engineer, alice@example.com"\n'
            'Output: {"name": "Alice Chen", "email": "alice@example.com", "role": "Lead Engineer"}\n'
            'Example 2:\nInput: "Sam Patel (sam@corp.org) - Data Analyst"\n'
            'Output: {"name": "Sam Patel", "email": "sam@corp.org", "role": "Data Analyst"}'
        )
    return (
        'Example 1:\nInput: "Brief input sample matching your task"\n'
        'Output: {"summary": "Structured result following the requested schema", "status": "complete"}\n'
        'Example 2:\nInput: "Second edge-case input sample"\n'
        'Output: {"summary": "Consistent formatted result", "status": "complete"}'
    )


def apply_pattern_and_llm_adaptation(
    prompt_text: str,
    technique: str,
    task_category: str = "General",
    target_llm: str = "Gemini",
) -> str:
    """Adapt the prompt structure to the selected technique and Target LLM family."""
    llm = _normalize_llm(target_llm)
    role = f"expert {task_category}" if task_category and task_category != "General" else "expert assistant"
    base = prompt_text.strip()

    if technique == "Chain-of-Thought":
        directive = "Think through the problem step by step before giving your final answer. Verify assumptions and edge cases."
        examples_block = ""
    elif technique == "Few-Shot":
        directive = "Follow the exact format and conventions demonstrated in the examples below."
        examples_block = _synthesize_examples(task_category)
    else:
        directive = "Provide a direct, accurate, well-structured response without unnecessary filler."
        examples_block = ""

    if llm == "Claude":
        parts = [
            f"<context>Act as an {role}.</context>",
            f"<task>{base}</task>",
            f"<constraints>{directive} Be concise and factual.</constraints>",
        ]
        if examples_block:
            parts.append(f"<examples>\n{examples_block}\n</examples>")
        return "\n".join(parts)

    if llm == "GPT":
        parts = [
            f"### Role\nAct as an {role}.",
            f"### Task\n{base}",
            f"### Instructions\n- {directive}\n- Use clear Markdown headings and concise bullet points.",
        ]
        if examples_block:
            parts.append(f"### Examples\n{examples_block}")
        return "\n\n".join(parts)

    if llm == "Llama":
        parts = [
            f"Role: {role}.",
            f"Task: {base}",
            f"Rules: {directive} Output cleanly formatted text only.",
        ]
        if examples_block:
            parts.append(f"Examples:\n{examples_block}")
        return "\n".join(parts)

    # Gemini (context-first framing)
    parts = [
        f"Context: You are an {role}.",
        f"Objective: {base}",
        f"Guidelines:\n- {directive}\n- Present the response in clean, scannable sections.",
    ]
    if examples_block:
        parts.append(f"Examples:\n{examples_block}")
    return "\n\n".join(parts)
