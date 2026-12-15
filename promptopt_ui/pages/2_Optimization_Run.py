import difflib
from html import escape
from typing import Any, Dict, List, Optional
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils.ui import (
    PALETTE,
    init_session_state,
    lucide_icon,
    render_empty_state,
    render_header,
    render_stepper,
)
import api_client

init_session_state()

render_header(
    "Optimization Runs",
    "Manage optimization runs and inspect Bayesian Search convergence and Gradient-Inspired textual refinement.",
    icon_name="workflow",
)
render_stepper(active_stage=2)


def _est_tokens(text: str) -> int:
    return max(0, round(len(text or "") / 4)) if (text or "").strip() else 0


def _build_unified_runs() -> List[Dict[str, Any]]:
    runs: List[Dict[str, Any]] = []
    seen_keys = set()

    # 1. Include active / session runs first (carry target_llm / prompt_name / weaknesses)
    session_candidates: List[Dict[str, Any]] = []
    if st.session_state.get("optimization"):
        session_candidates.append(st.session_state["optimization"])
    for sr in st.session_state.get("session_runs", []):
        session_candidates.append(sr)

    session_by_pid: Dict[int, Dict[str, Any]] = {}
    for sr in session_candidates:
        pid = sr.get("prompt_id")
        if pid is not None and pid not in session_by_pid:
            session_by_pid[int(pid)] = sr

    # 2. Load persisted optimization runs from SQLite via GET /history
    history_rows: List[Dict[str, Any]] = []
    backend_error: Optional[str] = None
    try:
        limit = int(st.session_state.get("settings", {}).get("history_limit", 50))
        history_rows = api_client.get_history(limit=limit)
    except api_client.APIClientError as exc:
        backend_error = str(exc)

    for rec in history_rows:
        pid = rec.get("id")
        opts = rec.get("optimizations", [])
        resps = rec.get("responses", [])
        sess_meta = session_by_pid.get(int(pid), {}) if pid is not None else {}

        target_llm = sess_meta.get("target_llm")
        if not target_llm and resps:
            target_llm = api_client.friendly_llm_name(resps[-1].get("model_name", ""))
        if not target_llm:
            target_llm = "Unspecified"

        for opt_rec in opts:
            opt_id = opt_rec.get("id")
            key = (pid, opt_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            orig_score = float(rec.get("overall_score", 0.0))
            opt_score = float(opt_rec.get("optimized_score", orig_score))
            orig_prompt = rec.get("prompt_text", "")
            opt_prompt = opt_rec.get("optimized_text", "")

            runs.append(
                {
                    "run_key": f"db_{pid}_{opt_id}",
                    "prompt_id": pid,
                    "opt_id": opt_id,
                    "prompt_name": sess_meta.get("prompt_name", ""),
                    "target_llm": target_llm,
                    "original_prompt": orig_prompt,
                    "optimized_prompt": opt_prompt,
                    "original_score": orig_score,
                    "optimized_score": opt_score,
                    "improved": opt_score > orig_score,
                    "prompting_technique": opt_rec.get("prompting_technique", "Zero-Shot"),
                    "iterations": int(opt_rec.get("iterations", 0)),
                    "candidates_tested": int(opt_rec.get("candidates_tested", 0)),
                    "optimization_history": opt_rec.get("history", []),
                    "weaknesses": rec.get("weaknesses", []),
                    "quality_threshold": sess_meta.get(
                        "quality_threshold",
                        st.session_state.get("quality_threshold", 85.0),
                    ),
                    "created_at": opt_rec.get("created_at") or rec.get("created_at"),
                    "method": "Bayesian Search + Gradient-Inspired Refinement",
                }
            )

    # 3. Include any session run not yet matched in DB (e.g. USE_MOCKS=true)
    for sr in session_candidates:
        pid = sr.get("prompt_id")
        if any(r.get("prompt_id") == pid for r in runs):
            continue
        orig_score = float(sr.get("original_score", 0.0))
        opt_score = float(sr.get("optimized_score", orig_score))
        runs.append(
            {
                "run_key": f"sess_{pid or len(runs)}",
                "prompt_id": pid,
                "opt_id": None,
                "prompt_name": sr.get("prompt_name", ""),
                "target_llm": sr.get("target_llm", "Unspecified"),
                "original_prompt": sr.get("original_prompt", ""),
                "optimized_prompt": sr.get("optimized_prompt", ""),
                "original_score": orig_score,
                "optimized_score": opt_score,
                "improved": bool(sr.get("improved", opt_score > orig_score)),
                "prompting_technique": sr.get("prompting_technique", "Zero-Shot"),
                "iterations": int(sr.get("iterations", 0)),
                "candidates_tested": int(sr.get("candidates_tested", 0)),
                "optimization_history": sr.get("optimization_history", []),
                "weaknesses": sr.get("weaknesses", []),
                "quality_threshold": sr.get(
                    "quality_threshold",
                    st.session_state.get("quality_threshold", 85.0),
                ),
                "created_at": "Current Session",
                "method": "Bayesian Search + Gradient-Inspired Refinement",
            }
        )

    if backend_error:
        st.warning(f"Backend notice: {backend_error}")

    return runs


top_l, top_r = st.columns([3.5, 1.0])
with top_r:
    if st.button("+ New Optimization", type="primary", use_container_width=True):
        st.session_state["active_view"] = "New Optimization"
        st.rerun()

runs = _build_unified_runs()

if not runs:
    render_empty_state(
        "No optimization runs available",
        "Run an optimization from New Optimization to view Bayesian Search iterations and refined prompts.",
        icon_name="workflow",
    )
    st.stop()

# Optimization Run List Table
st.subheader("Optimization Run List")
table_rows = []
for r in runs:
    orig_tok = _est_tokens(r["original_prompt"])
    opt_tok = _est_tokens(r["optimized_prompt"])
    status = "Improved" if r["improved"] else "No Improvement"
    title_preview = r["prompt_name"] or (r["original_prompt"][:52] + ("..." if len(r["original_prompt"]) > 52 else ""))
    table_rows.append(
        {
            "Prompt ID": f"#{r['prompt_id']}" if r["prompt_id"] is not None else "Session",
            "Prompt": title_preview,
            "Status": status,
            "Target LLM": r["target_llm"],
            "Quality Score": f"{r['original_score']:.1f} -> {r['optimized_score']:.1f}",
            "Prompt Est. Tokens": f"{orig_tok} -> {opt_tok}",
            "Method": f"Bayesian + Refinement ({r['prompting_technique']})",
            "Created": str(r["created_at"] or "")[:16].replace("T", " "),
        }
    )

df = pd.DataFrame(table_rows)
st.dataframe(df, use_container_width=True, hide_index=True)

# View Details Selector
run_labels = [
    f"{'#' + str(r['prompt_id']) if r['prompt_id'] is not None else 'Session'} · "
    f"{(r['prompt_name'] or r['original_prompt'][:45]).strip()} "
    f"({r['original_score']:.1f} -> {r['optimized_score']:.1f})"
    for r in runs
]

default_idx = 0
preferred_pid = st.session_state.get("selected_run_id")
if preferred_pid is not None:
    for idx, r in enumerate(runs):
        if r.get("prompt_id") == preferred_pid:
            default_idx = idx
            break

selected_label = st.selectbox(
    "View Details for Run",
    options=run_labels,
    index=default_idx,
)
sel_run = runs[run_labels.index(selected_label)]
st.session_state["selected_run_id"] = sel_run.get("prompt_id")

st.divider()

# Run Details Summary Header
init_s = float(sel_run["original_score"])
opt_s = float(sel_run["optimized_score"])
delta_s = opt_s - init_s
orig_tok = _est_tokens(sel_run["original_prompt"])
opt_tok = _est_tokens(sel_run["optimized_prompt"])

status_pill = (
    '<span class="po-pill po-pill-ok">IMPROVED</span>'
    if sel_run["improved"]
    else '<span class="po-pill po-pill-warn">NO SCORE GAIN</span>'
)
st.markdown(
    f"### Run Details {status_pill} "
    f'<span class="po-pill po-pill-accent">{escape(sel_run["prompting_technique"])}</span>'
    f'<span class="po-pill">Target LLM: {escape(sel_run["target_llm"])}</span>',
    unsafe_allow_html=True,
)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Quality Score (Orig -> Opt)", f"{init_s:.1f} -> {opt_s:.1f}", delta=f"{delta_s:+.1f}")
m2.metric("Bayesian Iterations / Candidates", f"{sel_run['iterations']} / {sel_run['candidates_tested']}")
m3.metric("Prompting Technique", sel_run["prompting_technique"])
m4.metric("Prompt Est. Tokens", f"{orig_tok} -> {opt_tok}", delta=f"{opt_tok - orig_tok:+d} est.")

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

# Workflow Inspection: Bayesian Search & Gradient-Inspired Refinement
left_col, right_col = st.columns([1.8, 1.0], gap="large")

with left_col:
    with st.container(border=True):
        st.markdown(
            f'<div class="po-card-title">{lucide_icon("activity", 14, PALETTE["accent_blue"])} '
            "Stage 1 & 2 · Bayesian Search Convergence (scikit-optimize)</div>",
            unsafe_allow_html=True,
        )
        history_pts = sel_run.get("optimization_history") or []
        if history_pts:
            iters = [int(pt.get("iteration", i + 1)) for i, pt in enumerate(history_pts)]
            scores = [float(pt.get("score", 0.0)) for pt in history_pts]
            indices = [pt.get("index", "-") for pt in history_pts]

            best_so_far = []
            cur_best = init_s
            for s in scores:
                cur_best = max(cur_best, s)
                best_so_far.append(cur_best)

            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=iters,
                    y=best_so_far,
                    mode="lines",
                    name="Best Score So Far",
                    line=dict(color=PALETTE["navy"], width=2.5),
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=iters,
                    y=scores,
                    mode="markers",
                    name="Evaluated Candidate",
                    marker=dict(color=PALETTE["accent_blue"], size=9),
                    text=[f"Candidate idx: {idx}" for idx in indices],
                )
            )
            thresh = float(sel_run.get("quality_threshold", 85.0))
            fig.add_hline(
                y=thresh,
                line_dash="dash",
                line_color=PALETTE["success"],
                annotation_text=f"Quality Threshold ({thresh:.0f})",
            )
            fig.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                font=dict(family="Inter, sans-serif", color=PALETTE["text_primary"]),
                margin=dict(l=16, r=16, t=24, b=16),
                height=290,
                xaxis_title="Bayesian Search Iteration",
                yaxis_title="Prompt Quality Score",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig, use_container_width=True)

            hist_df = pd.DataFrame(
                [
                    {
                        "Iteration": pt.get("iteration"),
                        "Candidate Index": pt.get("index"),
                        "Evaluated Score": round(float(pt.get("score", 0.0)), 2),
                    }
                    for pt in history_pts
                ]
            )
            st.dataframe(hist_df, use_container_width=True, hide_index=True)
        else:
            st.info(
                "No Bayesian search iteration points were returned for this run "
                "(e.g., single candidate evaluated or empty search trace)."
            )

with right_col:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Optimization Workflow Summary</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <p style="font-size:13px; margin-bottom:8px;"><strong>Method:</strong> {escape(sel_run['method'])}</p>
            <p style="font-size:13px; margin-bottom:8px;"><strong>1. Weakness Analysis:</strong> Member 1 scored <code>{init_s:.1f}</code> and identified {len(sel_run.get('weaknesses') or [])} weakness(es).</p>
            <p style="font-size:13px; margin-bottom:8px;"><strong>2. Bayesian Search:</strong> Evaluated <code>{sel_run['candidates_tested']}</code> unique candidate(s) across <code>{sel_run['iterations']}</code> iteration(s).</p>
            <p style="font-size:13px; margin-bottom:0;"><strong>3. Gradient-Inspired Refinement:</strong> Iteratively retained textual adjustments that improved Member 1's score to <code>{opt_s:.1f}</code>.</p>
            """,
            unsafe_allow_html=True,
        )

    with st.container(border=True):
        st.markdown('<div class="po-card-title">Detected Weaknesses (Input)</div>', unsafe_allow_html=True)
        weaknesses = sel_run.get("weaknesses") or []
        if weaknesses:
            for w in weaknesses:
                st.markdown(f"- {w}")
        else:
            st.caption("No weaknesses recorded or run met quality criteria.")

# Original vs Optimized Prompt & Diff
st.subheader("Original vs. Optimized Prompt (Gradient-Inspired Refinement Output)")
p_col1, p_col2 = st.columns(2, gap="large")
with p_col1:
    with st.container(border=True):
        st.markdown(f"**Original Prompt** (`Score: {init_s:.1f}`)")
        st.code(sel_run["original_prompt"], language="text")
with p_col2:
    with st.container(border=True):
        st.markdown(f"**Optimized Prompt** (`Score: {opt_s:.1f}`)")
        st.code(sel_run["optimized_prompt"], language="text")

diff_lines = list(
    difflib.unified_diff(
        sel_run["original_prompt"].splitlines(),
        sel_run["optimized_prompt"].splitlines(),
        fromfile="original",
        tofile="optimized",
        lineterm="",
    )
)
if diff_lines:
    with st.expander("Textual Refinement Diff", expanded=False):
        st.code("\n".join(diff_lines), language="diff")

# Actions to continue workflow
act1, act2, _ = st.columns([1.4, 1.4, 2.0])
with act1:
    if st.button("Compare in LLM Comparison", type="primary", use_container_width=True):
        st.session_state["prompt"] = sel_run["original_prompt"]
        st.session_state["optimization"] = sel_run
        st.session_state["analysis"] = {"prompt_id": sel_run.get("prompt_id"), "overall_score": init_s}
        st.session_state["original_generation"] = None
        st.session_state["optimized_generation"] = None
        st.session_state["evaluation"] = None
        st.session_state["active_view"] = "LLM Comparison"
        st.rerun()
with act2:
    if st.button("Reuse in New Optimization", use_container_width=True):
        st.session_state["prompt_name"] = sel_run.get("prompt_name", "")
        st.session_state["prompt"] = sel_run["original_prompt"]
        st.session_state["analysis"] = None
        st.session_state["optimization"] = None
        st.session_state["active_view"] = "New Optimization"
        st.rerun()
