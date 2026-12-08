import streamlit as st

METRIC_LABELS = {
    "clarity": "Clarity",
    "context": "Context",
    "specificity": "Specificity",
    "intent": "Intent",
    "constraints": "Constraints",
    "output_format": "Output Format",
    "examples": "Examples",
}


def init_session_state() -> None:
    """Initialize shared state across all PromptOpt pages."""
    defaults = {
        "prompt": "",
        "target_llm": "GPT",
        "task_category": "General",
        "examples": "",
        "tau": 75,
        "call_budget": 12,
        "target_score": 80,
        "analysis": None,
        "optimization": None,
        "original_generation": None,
        "optimized_generation": None,
        "evaluation": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def render_stepper(active_stage: int) -> None:
    """Render the 3-stage pipeline stepper (1=Analysis, 2=Optimization, 3=Evaluation)."""
    stages = [
        (1, "Stage 1: Input, Analysis & Threshold"),
        (2, "Stage 2: Candidates, Bayesian Search & Generate"),
        (3, "Stage 3: Evaluate, Compare & Records"),
    ]
    parts = ['<div class="po-stepper">']
    for num, label in stages:
        if num < active_stage:
            cls = "po-step po-step-done"
        elif num == active_stage:
            cls = "po-step po-step-active"
        else:
            cls = "po-step"
        parts.append(f'<div class="{cls}">{label}</div>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_metric_bar(key: str, score: float, weak_threshold: float = 50.0) -> None:
    """Render a single metric bar with monospace score and orange pill if below threshold."""
    label = METRIC_LABELS.get(key, key.replace("_", " ").title())
    is_weak = score < weak_threshold
    color = "#9A4605" if is_weak else "#0B6B5F"
    pill = '<span class="po-pill po-pill-warn">WEAK</span>' if is_weak else ""
    pct = max(0.0, min(100.0, float(score)))

    html = f"""
    <div class="po-metric-row">
        <div class="po-metric-header">
            <span class="po-metric-label">{label} {pill}</span>
            <span class="po-metric-value" style="color: {color};">{pct:.1f}</span>
        </div>
        <div class="po-bar-track">
            <div class="po-bar-fill" style="width: {pct}%; background-color: {color};"></div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_verdict_banner(score: float, tau: int) -> None:
    """Render threshold decision banner comparing score against tau."""
    if score >= tau:
        cls = "po-verdict po-verdict-ok"
        msg = f"PASS: Score {score:.1f} meets or exceeds threshold tau ({tau}). Optimization is optional."
    else:
        cls = "po-verdict po-verdict-warn"
        msg = f"BELOW THRESHOLD: Score {score:.1f} is below tau ({tau}). Optimization recommended."
    st.markdown(f'<div class="{cls}">{msg}</div>', unsafe_allow_html=True)
