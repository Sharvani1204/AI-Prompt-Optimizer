from html import escape
from typing import Any, Dict, List, Optional
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils.ui import (
    PALETTE,
    init_session_state,
    render_empty_state,
    render_header,
    render_stepper,
)
from components import RESPONSE_METRIC_LABELS, to_pct_score
import api_client

init_session_state()

render_header(
    "LLM Comparison",
    "Compare prompt quality, evaluated response quality, latency, and token metrics across GPT, Gemini, Claude, and Llama.",
    icon_name="git-compare-arrows",
)
render_stepper(active_stage=3)


def _est_tokens(text: str) -> int:
    return max(0, round(len(text or "") / 4)) if (text or "").strip() else 0


# 1. Prompt Pair Source Selection
opt_session = st.session_state.get("optimization") or {}
default_orig = opt_session.get("original_prompt") or st.session_state.get("prompt", "")
default_opt = opt_session.get("optimized_prompt") or ""
default_pid = opt_session.get("prompt_id") or (st.session_state.get("analysis") or {}).get("prompt_id")

history_rows: List[Dict[str, Any]] = []
try:
    history_rows = api_client.get_history(limit=int(st.session_state.get("settings", {}).get("history_limit", 50)))
except api_client.APIClientError:
    history_rows = []

with st.container(border=True):
    st.markdown('<div class="po-card-title">Comparison Setup</div>', unsafe_allow_html=True)

    source_mode = st.radio(
        "Prompt Pair Source",
        options=["Active Workbench / Manual Input", "Load from Stored History"],
        horizontal=True,
    )

    orig_prompt = default_orig
    opt_prompt = default_opt
    active_prompt_id: Optional[int] = default_pid

    if source_mode == "Load from Stored History":
        opt_history = [r for r in history_rows if r.get("optimizations")]
        if not opt_history:
            st.info("No stored optimization pairs found in SQLite history yet.")
        else:
            choices = [
                f"#{r['id']} · {(r.get('prompt_text', '')[:55]).replace(chr(10), ' ')}"
                for r in opt_history
            ]
            chosen = st.selectbox("Select Historical Prompt Pair", choices)
            rec = opt_history[choices.index(chosen)]
            orig_prompt = rec.get("prompt_text", "")
            opt_prompt = rec["optimizations"][-1].get("optimized_text", "")
            active_prompt_id = rec.get("id")

            # Offer historical evaluations if present in DB
            if rec.get("responses") and st.button("Load Stored DB Evaluations for This Prompt"):
                loaded = []
                for resp in rec["responses"]:
                    loaded.append(
                        {
                            "llm": api_client.friendly_llm_name(resp.get("model_name", "")),
                            "model_name": resp.get("model_name", ""),
                            "mode": "Stored DB Record",
                            "original_response": resp.get("original_response", ""),
                            "optimized_response": resp.get("optimized_response", ""),
                            "overall_score": resp.get("overall_score"),
                            "improvement": resp.get("improvement"),
                            "better_response": resp.get("better_response"),
                            "metrics": resp.get("metrics", {}),
                            "latency_orig_s": None,
                            "latency_opt_s": None,
                            "est_tokens_orig": _est_tokens(orig_prompt) + _est_tokens(resp.get("original_response", "")),
                            "est_tokens_opt": _est_tokens(opt_prompt) + _est_tokens(resp.get("optimized_response", "")),
                        }
                    )
                st.session_state["comparison_results"] = loaded
                st.success(f"Loaded {len(loaded)} stored evaluation(s) from database.")

    pc1, pc2 = st.columns(2, gap="medium")
    with pc1:
        orig_prompt = st.text_area("Original Prompt", value=orig_prompt, height=130, placeholder="Enter original prompt...")
    with pc2:
        opt_prompt = st.text_area("Optimized Prompt", value=opt_prompt, height=130, placeholder="Enter optimized prompt...")

    all_llms = api_client.LLM_OPTIONS
    default_llm = st.session_state.get("target_llm", "GPT")
    selected_llms = st.multiselect(
        "Target LLMs to Compare",
        options=all_llms,
        default=[default_llm] if default_llm in all_llms else ["GPT"],
    )

    # Show provider execution mode transparently
    mode_badges = []
    for llm in all_llms:
        env_var = api_client.PROVIDER_ENV_MAP.get(llm, "")
        has_openai = llm == "GPT" and bool(st.session_state.get("api_keys", {}).get(env_var, ""))
        if has_openai:
            mode_badges.append(f'<span class="po-pill po-pill-ok">{llm}: Live OpenAI Key</span>')
        else:
            mode_badges.append(f'<span class="po-pill po-pill-warn">{llm}: Simulated Backend Mode</span>')
    st.markdown("".join(mode_badges), unsafe_allow_html=True)
    st.caption(
        "Note: Backend /generate uses live OpenAI API calls when OPENAI_API_KEY is configured for GPT, "
        "and falls back to api.py's built-in deterministic research simulator when keys or provider adapters are absent."
    )

    run_cmp_col, score_col = st.columns([1.4, 1.4])
    run_clicked = run_cmp_col.button("Run LLM Comparison", type="primary", use_container_width=True)
    analyze_pair_clicked = score_col.button("Score Both Prompts (Member 1)", use_container_width=True)

if analyze_pair_clicked:
    if not orig_prompt.strip() or not opt_prompt.strip():
        st.warning("Provide both Original and Optimized prompts to score prompt quality.")
    else:
        try:
            orig_a = api_client.analyze_prompt(orig_prompt)
            opt_a = api_client.analyze_prompt(opt_prompt)
            st.session_state["cmp_prompt_scores"] = {
                "original": float(orig_a.get("overall_score", 0.0)),
                "optimized": float(opt_a.get("overall_score", 0.0)),
                "orig_grade": orig_a.get("grade", ""),
                "opt_grade": opt_a.get("grade", ""),
            }
        except api_client.APIClientError as err:
            st.error(str(err))

if run_clicked:
    if not orig_prompt.strip() or not opt_prompt.strip():
        st.warning("Both Original Prompt and Optimized Prompt are required.")
    elif not selected_llms:
        st.warning("Select at least one LLM to compare.")
    else:
        results: List[Dict[str, Any]] = []
        with st.spinner("Generating and evaluating responses across selected LLMs..."):
            try:
                # Score prompts if not already scored for this pair
                orig_a = api_client.analyze_prompt(orig_prompt)
                opt_a = api_client.analyze_prompt(opt_prompt)
                st.session_state["cmp_prompt_scores"] = {
                    "original": float(orig_a.get("overall_score", 0.0)),
                    "optimized": float(opt_a.get("overall_score", 0.0)),
                    "orig_grade": orig_a.get("grade", ""),
                    "opt_grade": opt_a.get("grade", ""),
                }
                if active_prompt_id is None:
                    active_prompt_id = orig_a.get("prompt_id")

                for llm in selected_llms:
                    model_id = api_client.resolve_model_name(llm)
                    env_var = api_client.PROVIDER_ENV_MAP.get(llm, "")
                    session_key = st.session_state.get("api_keys", {}).get(env_var, "") or None

                    gen_orig = api_client.generate_response(
                        prompt=orig_prompt,
                        model_name=model_id,
                        is_optimized=False,
                        api_key=session_key if llm == "GPT" else None,
                    )
                    gen_opt = api_client.generate_response(
                        prompt=opt_prompt,
                        model_name=model_id,
                        is_optimized=True,
                        api_key=session_key if llm == "GPT" else None,
                    )
                    ev = api_client.evaluate_responses(
                        original_response=gen_orig.get("response_text", ""),
                        optimized_response=gen_opt.get("response_text", ""),
                        model_name=model_id,
                        prompt_id=active_prompt_id,
                    )

                    is_live = llm == "GPT" and bool(session_key)
                    results.append(
                        {
                            "llm": llm,
                            "model_name": model_id,
                            "mode": "Live API" if is_live else "Simulated Fallback",
                            "original_response": gen_orig.get("response_text", ""),
                            "optimized_response": gen_opt.get("response_text", ""),
                            "overall_score": ev.get("overall_score"),
                            "improvement": ev.get("improvement"),
                            "better_response": ev.get("better_response"),
                            "metrics": ev.get("metrics", {}),
                            "latency_orig_s": gen_orig.get("latency_s"),
                            "latency_opt_s": gen_opt.get("latency_s"),
                            "est_tokens_orig": _est_tokens(orig_prompt) + _est_tokens(gen_orig.get("response_text", "")),
                            "est_tokens_opt": _est_tokens(opt_prompt) + _est_tokens(gen_opt.get("response_text", "")),
                        }
                    )

                st.session_state["comparison_results"] = results
                st.success(f"Completed comparison for {len(results)} LLM(s).")
            except api_client.APIClientError as err:
                st.error(str(err))

# Prompt Quality Banner if scored
prompt_scores = st.session_state.get("cmp_prompt_scores")
if prompt_scores:
    ps1, ps2, ps3 = st.columns(3)
    ps1.metric("Original Prompt Quality", f"{prompt_scores['original']:.1f} / 100", prompt_scores.get("orig_grade", ""))
    ps2.metric(
        "Optimized Prompt Quality",
        f"{prompt_scores['optimized']:.1f} / 100",
        delta=f"{prompt_scores['optimized'] - prompt_scores['original']:+.1f}",
    )
    ps3.metric("Optimized Prompt Grade", prompt_scores.get("opt_grade", "N/A"))

# 2. Multi-LLM Comparison Matrix (GPT, Gemini, Claude, Llama)
st.subheader("Multi-LLM Comparison Matrix")
comp_results: List[Dict[str, Any]] = st.session_state.get("comparison_results", [])
by_llm = {r["llm"]: r for r in comp_results}

matrix_rows = []
for llm in api_client.LLM_OPTIONS:
    r = by_llm.get(llm)
    if r:
        lat_o = r.get("latency_orig_s")
        lat_p = r.get("latency_opt_s")
        if lat_o is not None and lat_p is not None:
            lat_str = f"{lat_o:.3f}s / {lat_p:.3f}s"
        else:
            lat_str = "Unavailable (not stored in DB)"
        tok_str = f"{r['est_tokens_orig']} / {r['est_tokens_opt']} (est.)"
        matrix_rows.append(
            {
                "LLM": f"{llm} ({r['model_name']})",
                "Execution Mode": r["mode"],
                "Prompt Quality": (
                    f"{prompt_scores['original']:.1f} -> {prompt_scores['optimized']:.1f}"
                    if prompt_scores
                    else "Not scored"
                ),
                "Response Quality Score": f"{r['overall_score']} / 100" if r.get("overall_score") is not None else "Unavailable",
                "Score Improvement": f"{float(r['improvement']):+.2f}" if r.get("improvement") is not None else "Unavailable",
                "Better Response": str(r.get("better_response", "Unavailable")).title(),
                "Latency (Orig / Opt)": lat_str,
                "Token Usage (Orig / Opt)": tok_str,
                "Estimated Cost": "Unavailable (not reported by backend)",
            }
        )
    else:
        matrix_rows.append(
            {
                "LLM": f"{llm} ({api_client.resolve_model_name(llm)})",
                "Execution Mode": "Not run",
                "Prompt Quality": (
                    f"{prompt_scores['original']:.1f} -> {prompt_scores['optimized']:.1f}"
                    if prompt_scores
                    else "Unavailable"
                ),
                "Response Quality Score": "Not evaluated",
                "Score Improvement": "Unavailable",
                "Better Response": "Unavailable",
                "Latency (Orig / Opt)": "Unavailable",
                "Token Usage (Orig / Opt)": "Unavailable",
                "Estimated Cost": "Unavailable",
            }
        )

st.dataframe(pd.DataFrame(matrix_rows), use_container_width=True, hide_index=True)

if not comp_results:
    render_empty_state(
        "No LLM responses evaluated yet",
        "Select one or more LLMs above and click 'Run LLM Comparison' to evaluate responses and view charts.",
        icon_name="git-compare-arrows",
    )
    st.stop()

# 3. Charts for Actual Evaluated Data
st.subheader("Evaluated Response Charts")
chart_c1, chart_c2 = st.columns(2, gap="large")

with chart_c1:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Response Overall Quality by LLM</div>', unsafe_allow_html=True)
        fig_scores = go.Figure(
            data=[
                go.Bar(
                    x=[r["llm"] for r in comp_results],
                    y=[float(r.get("overall_score") or 0) for r in comp_results],
                    marker_color=PALETTE["navy"],
                    text=[str(r.get("overall_score", "N/A")) for r in comp_results],
                    textposition="outside",
                )
            ]
        )
        fig_scores.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(family="Inter, sans-serif", color=PALETTE["text_primary"]),
            margin=dict(l=16, r=16, t=20, b=16),
            height=280,
            yaxis=dict(range=[0, 110], title="Score (0-100)"),
        )
        st.plotly_chart(fig_scores, use_container_width=True)

with chart_c2:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Evaluation Dimension Breakdown (%)</div>', unsafe_allow_html=True)
        fig_dims = go.Figure()
        colors = [PALETTE["navy"], PALETTE["accent_blue"], PALETTE["success"], PALETTE["warning"]]
        dim_keys = list(RESPONSE_METRIC_LABELS.keys())
        for idx, r in enumerate(comp_results):
            m = r.get("metrics") or {}
            fig_dims.add_trace(
                go.Bar(
                    name=r["llm"],
                    x=[RESPONSE_METRIC_LABELS[k] for k in dim_keys],
                    y=[to_pct_score(float(m.get(k, 0.0))) for k in dim_keys],
                    marker_color=colors[idx % len(colors)],
                )
            )
        fig_dims.update_layout(
            barmode="group",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(family="Inter, sans-serif", color=PALETTE["text_primary"]),
            margin=dict(l=16, r=16, t=20, b=16),
            height=280,
            yaxis=dict(range=[0, 110], title="Metric (%)"),
        )
        st.plotly_chart(fig_dims, use_container_width=True)

# 4. Side-by-Side Response Inspector
st.subheader("Response Output Inspector")
tabs = st.tabs([f"{r['llm']} ({r['model_name']})" for r in comp_results])
for tab, r in zip(tabs, comp_results):
    with tab:
        o_col, p_col = st.columns(2, gap="large")
        with o_col:
            st.markdown("**Original Prompt Response**")
            st.text_area(
                "Original Response",
                value=r.get("original_response", ""),
                height=220,
                disabled=True,
                key=f"cmp_orig_resp_{r['llm']}",
                label_visibility="collapsed",
            )
        with p_col:
            st.markdown("**Optimized Prompt Response**")
            st.text_area(
                "Optimized Response",
                value=r.get("optimized_response", ""),
                height=220,
                disabled=True,
                key=f"cmp_opt_resp_{r['llm']}",
                label_visibility="collapsed",
            )

# 5. User Feedback (Persisted via POST /feedback)
st.divider()
st.subheader("Submit Evaluation Feedback")
with st.container(border=True):
    fb_c1, fb_c2 = st.columns([1.0, 2.5])
    with fb_c1:
        rating_idx = st.feedback("stars")
    with fb_c2:
        fb_comment = st.text_input("Comments", placeholder="Notes on response structure, accuracy, or quality...")
    if st.button("Submit Feedback", type="primary"):
        stars = (rating_idx + 1) if rating_idx is not None else 5
        try:
            fb_res = api_client.submit_feedback(
                rating=stars,
                comments=fb_comment,
                prompt_id=active_prompt_id,
            )
            st.success(f"Feedback #{fb_res.get('id')} recorded in SQLite.")
        except api_client.APIClientError as err:
            st.error(str(err))
