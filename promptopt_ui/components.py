from html import escape
from typing import List
import streamlit as st
from utils.ui import PALETTE

METRIC_LABELS = {
    "clarity": "Clarity",
    "context": "Context",
    "specificity": "Specificity",
    "intent": "Intent",
    "constraints": "Constraints",
    "output_format": "Output Format",
    "examples": "Examples",
}

RESPONSE_METRIC_LABELS = {
    "relevance": "Relevance",
    "accuracy": "Accuracy",
    "completeness": "Completeness",
    "coherence": "Coherence",
    "helpfulness": "Helpfulness",
    "semantic_similarity": "Semantic Similarity",
}


def to_pct_score(raw_value: float) -> float:
    """Normalize Member 1 [0.0, 1.0] metric values to a [0, 100] scale if needed."""
    val = float(raw_value)
    if 0.0 <= val <= 1.0:
        val *= 100.0
    return max(0.0, min(100.0, val))


def render_metric_bar(key: str, score: float, weak_threshold: float = 40.0, label_map=None) -> None:
    """Render a metric progress bar using PromptOpt's navy/success/warning/error palette."""
    labels = label_map or METRIC_LABELS
    label = labels.get(key, key.replace("_", " ").title())
    pct = to_pct_score(score)

    if pct < weak_threshold:
        color = PALETTE["error"]
        pill = '<span class="po-pill po-pill-error">WEAK</span>'
    elif pct < 70.0:
        color = PALETTE["warning"]
        pill = '<span class="po-pill po-pill-warn">FAIR</span>'
    else:
        color = PALETTE["success"]
        pill = ""

    html = f"""
    <div class="po-metric-row">
        <div class="po-metric-header">
            <span class="po-metric-label">{escape(label)} {pill}</span>
            <span class="po-metric-value" style="color: {color};">{pct:.1f}%</span>
        </div>
        <div class="po-bar-track">
            <div class="po-bar-fill" style="width: {pct:.1f}%; background-color: {color};"></div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_verdict_banner(score: float, threshold: float, grade: str = "") -> None:
    """Render threshold decision banner comparing prompt score against quality_threshold."""
    grade_str = f" (Grade: {escape(grade)})" if grade else ""
    if score >= threshold:
        cls = "po-verdict po-verdict-ok"
        msg = (
            f"Quality threshold met: Score {score:.1f}/100{grade_str} meets or exceeds "
            f"target threshold ({threshold:.0f})."
        )
    else:
        cls = "po-verdict po-verdict-warn"
        msg = (
            f"Below target threshold: Score {score:.1f}/100{grade_str} is below "
            f"{threshold:.0f}. Bayesian Search and Gradient-Inspired Refinement recommended."
        )
    st.markdown(f'<div class="{cls}">{msg}</div>', unsafe_allow_html=True)


def render_weaknesses_list(weaknesses: List[str]) -> None:
    if not weaknesses:
        st.success("No major structural weaknesses detected below threshold.")
        return
    for item in weaknesses:
        st.markdown(
            f'<div class="po-verdict po-verdict-warn" style="margin:6px 0; padding:8px 12px;">{escape(item)}</div>',
            unsafe_allow_html=True,
        )
