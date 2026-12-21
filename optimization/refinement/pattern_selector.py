"""
optimization/refinement/pattern_selector.py

Deterministic adaptive prompting technique selector and Target LLM formatter:
- Few-Shot: Explicit structured extraction, classification, conversion, parsing, and strict transformation tasks.
- Chain-of-Thought (CoT): Explicit coding, debugging, math/logic, planning, and multi-step analysis.
- Zero-Shot (Structured): Direct questions, explanations, summaries, and general writing.
"""

import re
from typing import Any, Dict, List


_FEW_SHOT_RE = re.compile(
    r"\b(extract|classify|classification|categorize|label|sentiment|convert|transform|parse|tag|regex)\b",
    re.IGNORECASE,
)
_COT_RE = re.compile(
    r"\b(debug|prove|proof|time complexity|space complexity|algorithm|analyze|analyse|compare|"
    r"evaluate|plan|strategy|design|architect|step[- ]by[- ]step|trade[- ]off|"
    r"calculate|solve|derive|equation|math|logic|optimize|refactor|troubleshoot|diagnose|"
    r"write a python|implement|build a|create a python)\b",
    re.IGNORECASE,
)
_STRUCTURED_HINT_RE = re.compile(r"\b(json|csv|xml|yaml|schema|table|template|format|list)\b", re.IGNORECASE)


def _normalize_llm(target_llm: str) -> str:
    low = (target_llm or "Gemini").lower()
    if "claude" in low or "anthropic" in low:
        return "Claude"
    if "gpt" in low or "openai" in low:
        return "GPT"
    if "llama" in low or "groq" in low:
        return "Llama"
    return "Gemini"


def _infer_task_domain(prompt_text: str, task_category: str) -> str:
    combined = f"{task_category or ''} {prompt_text or ''}".lower()
    low = (prompt_text or "").lower()
    # Avoid classifying ordinary API explanations ("explain how an API works") as coding
    is_explanation = low.startswith(("explain ", "what is ", "how does ", "describe "))
    if not is_explanation and any(
        k in combined for k in ("code", "python", "javascript", "function", "bug", "debug", "sql", "algorithm", "implement")
    ):
        return "coding"
    if any(k in combined for k in ("json", "csv", "xml", "extract", "schema", "dataset", "metric", "data analysis")):
        return "data"
    if any(k in combined for k in ("classify", "classification", "sentiment", "categorize", "label")):
        return "classification"
    if any(k in combined for k in ("email", "letter", "memo", "draft", "proposal", "creative writing")):
        return "writing"
    if is_explanation or any(k in combined for k in ("education", "teach", "tutorial")):
        return "education"
    return "general"


def select_prompt_pattern(
    prompt_text: str,
    task_category: str = "General",
    weaknesses: List[str] | None = None,
    target_llm: str = "Gemini",
) -> Dict[str, Any]:
    """Select the most suitable prompting technique deterministically with a 1-line rationale."""
    text = (prompt_text or "").strip()
    task_low = (task_category or "General").lower()
    llm = _normalize_llm(target_llm)
    weakness_low = " ".join(weaknesses or []).lower()

    # Priority 1: Explicit extraction, classification, conversion, parsing, regex -> Few-Shot
    if _FEW_SHOT_RE.search(text) or any(
        k in task_low for k in ("extract", "classification", "transform", "conversion", "parsing")
    ):
        return {
            "technique": "Few-Shot",
            "rationale": f"Structured extraction, classification, conversion, or parsing task; in-context examples improve {llm} consistency.",
            "target_llm": llm,
        }

    # Priority 2: Explicit coding, debugging, math, complex analysis, planning -> Chain-of-Thought
    if _COT_RE.search(text) or any(k in task_low for k in ("coding", "data analysis", "math", "logic", "debug")):
        return {
            "technique": "Chain-of-Thought",
            "rationale": f"Multi-step reasoning, coding, or technical analysis detected; concise key-step verification improves {llm} accuracy.",
            "target_llm": llm,
        }

    # Priority 3 (secondary signal): Upgrade Zero-Shot -> Few-Shot ONLY when exact examples/output_format
    # weakness coincides with a structured-output hint AND 2 suitable examples can actually be generated.
    weakness_set = {w.strip().lower() for w in (weaknesses or []) if isinstance(w, str)}
    has_examples_or_format_weakness = any(
        w.startswith("no examples provided") or w.startswith("no output format specified")
        for w in weakness_set
    )
    if (
        has_examples_or_format_weakness
        and _STRUCTURED_HINT_RE.search(text)
        and _synthesize_examples(f"{task_category} {text}").count("Example ") >= 2
    ):
        return {
            "technique": "Few-Shot",
            "rationale": f"Format/examples weakness with structured output hint; two in-context examples improve {llm} consistency.",
            "target_llm": llm,
        }

    # Default: Direct questions, explanations, summaries, general writing -> Zero-Shot
    return {
        "technique": "Zero-Shot",
        "rationale": f"Direct task or general writing query; structured zero-shot framing keeps {llm} output concise and focused.",
        "target_llm": llm,
    }


def _synthesize_examples(task_category: str) -> str:
    """Return two task-relevant input/output examples without fabricating domain facts."""
    task_low = (task_category or "General").lower()
    if any(k in task_low for k in ("classif", "sentiment", "categor", "label")):
        return (
            'Example 1:\nInput: "<positive item>"\nOutput: "positive"\n'
            'Example 2:\nInput: "<negative item>"\nOutput: "negative"'
        )
    if "regex" in task_low:
        return (
            'Example 1:\nPattern: "^[A-Z]{2}-\\d{4}$"\nInput: "AB-1234"\nOutput: "MATCH"\n'
            'Example 2:\nPattern: "^[A-Z]{2}-\\d{4}$"\nInput: "ab-12"\nOutput: "NO_MATCH"'
        )
    if "xml" in task_low:
        return (
            'Example 1:\nInput: "<sample record>"\nOutput: "<record><field>value</field></record>"\n'
            'Example 2:\nInput: "<second sample record>"\nOutput: "<record><field>value2</field></record>"'
        )
    if "csv" in task_low and "json" not in task_low:
        return (
            'Example 1:\nInput: "Alice Chen, Engineer, Boston"\nOutput: "name,role,city\\nAlice Chen,Engineer,Boston"\n'
            'Example 2:\nInput: "Sam Patel, Analyst, Austin"\nOutput: "name,role,city\\nSam Patel,Analyst,Austin"'
        )
    if any(k in task_low for k in ("json", "extract", "schema", "data", "transform", "parse", "convert")):
        return (
            'Example 1:\nInput: "<sample record matching your source text>"\n'
            'Output: {"field_1": "<value>", "field_2": "<value>"}\n'
            'Example 2:\nInput: "<second sample record>"\n'
            'Output: {"field_1": "<value>", "field_2": "<value>"}'
        )
    return ""


def _task_constraints(domain: str, technique: str) -> str:
    if technique == "Chain-of-Thought":
        base = (
            "Provide a concise explanation of key steps, state relevant assumptions, "
            "show important calculations or verification, and end with a clear final answer."
        )
    elif technique == "Few-Shot":
        base = "Follow the exact output structure and conventions shown above. Do not add unrelated commentary."
    else:
        base = "Provide a direct, accurate response that satisfies the requested deliverable."

    if domain == "coding":
        return f"{base} Prioritize correctness, edge cases, requested language, and readable code."
    if domain == "data":
        return f"{base} Ensure accurate interpretation, calculations, and adherence to the requested output format."
    if domain == "writing":
        return f"{base} Match the intended audience, tone, and requested format."
    if domain == "education":
        return f"{base} Use clear explanations suited to the request."
    return base


def apply_pattern_and_llm_adaptation(
    prompt_text: str,
    technique: str,
    task_category: str = "General",
    target_llm: str = "Gemini",
) -> str:
    """Adapt the prompt structure to the selected technique and Target LLM without altering intent."""
    llm = _normalize_llm(target_llm)
    base = prompt_text.strip()
    domain = _infer_task_domain(base, task_category)
    constraints = _task_constraints(domain, technique)
    examples_block = _synthesize_examples(f"{task_category} {base}") if technique == "Few-Shot" else ""

    role_line = (
        f"Act as a knowledgeable {task_category} specialist."
        if task_category and task_category.lower() not in ("general", "other (custom)")
        else ""
    )

    if llm == "Claude":
        parts = []
        if role_line:
            parts.append(f"<context>{role_line}</context>")
        parts.append(f"<task>{base}</task>")
        parts.append(f"<constraints>{constraints}</constraints>")
        if examples_block:
            parts.append(f"<examples>\n{examples_block}\n</examples>")
        return "\n".join(parts)

    if llm == "GPT":
        parts = []
        if role_line:
            parts.append(f"### Role\n{role_line}")
        parts.append(f"### Task\n{base}")
        parts.append(f"### Constraints & Output\n- {constraints}")
        if examples_block:
            parts.append(f"### Examples\n{examples_block}")
        return "\n\n".join(parts)

    if llm == "Llama":
        parts = []
        if role_line:
            parts.append(f"Role: {role_line}")
        parts.append(f"Task: {base}")
        parts.append(f"Constraints: {constraints}")
        if examples_block:
            parts.append(f"Examples:\n{examples_block}")
        return "\n".join(parts)

    # Gemini (context-first framing)
    parts = []
    if role_line:
        parts.append(f"Context: {role_line}")
    parts.append(f"Task: {base}")
    parts.append(f"Constraints & Output:\n- {constraints}")
    if examples_block:
        parts.append(f"Examples:\n{examples_block}")
    return "\n\n".join(parts)
