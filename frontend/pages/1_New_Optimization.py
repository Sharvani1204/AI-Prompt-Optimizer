from html import escape
import streamlit as st
from utils.ui import PALETTE, init_session_state, render_header, render_stepper
from components import METRIC_LABELS, render_metric_bar, render_verdict_banner, render_weaknesses_list
import api_client

init_session_state()

render_header(
    "Optimization",
    "Analyze prompt structure across 7 heuristic dimensions, run Bayesian Search + Gradient-Inspired Refinement, and inspect results in one view.",
    icon_name="wand-sparkles",
)
_opt_done = bool(st.session_state.get("optimization"))
_step1_bg = "#F1F5F9" if _opt_done else "#EEF4FF"
_step1_border = "#CBD5E1" if _opt_done else "#BFDBFE"
_step1_num_bg = "#475569" if _opt_done else "#0F2942"
_step1_txt = "#334155" if _opt_done else "#0F2942"

_step2_bg = "#EEF4FF" if _opt_done else "#F8FAFC"
_step2_border = "#BFDBFE" if _opt_done else "#E2E8F0"
_step2_num_bg = "#0F2942" if _opt_done else "#94A3B8"
_step2_txt = "#0F2942" if _opt_done else "#64748B"

st.markdown(
    f"""
    <div style="
        background:#FFFFFF;
        border:1px solid #E2E8F0;
        border-radius:14px;
        padding:10px 14px;
        margin:6px 0 14px 0;
        display:grid;
        grid-template-columns:1fr 1fr;
        gap:12px;
        box-shadow:0 1px 2px rgba(15,41,66,0.04);
    ">
        <div style="
            display:flex;
            align-items:center;
            justify-content:center;
            gap:10px;
            padding:10px 14px;
            border-radius:10px;
            background:{_step1_bg};
            border:1px solid {_step1_border};
        ">
            <span style="
                width:24px; height:24px; border-radius:999px;
                background:{_step1_num_bg}; color:#FFFFFF;
                display:inline-flex; align-items:center; justify-content:center;
                font-size:12px; font-weight:700; flex-shrink:0;
            ">1</span>
            <span style="font-size:13px; font-weight:600; color:{_step1_txt};">
                Analyze Prompt &amp; Detect Weaknesses
            </span>
        </div>
        <div style="
            display:flex;
            align-items:center;
            justify-content:center;
            gap:10px;
            padding:10px 14px;
            border-radius:10px;
            background:{_step2_bg};
            border:1px solid {_step2_border};
        ">
            <span style="
                width:24px; height:24px; border-radius:999px;
                background:{_step2_num_bg}; color:#FFFFFF;
                display:inline-flex; align-items:center; justify-content:center;
                font-size:12px; font-weight:700; flex-shrink:0;
            ">2</span>
            <span style="font-size:13px; font-weight:600; color:{_step2_txt};">
                Hybrid Optimization
            </span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Resolve current Target LLM immediately from widget state to avoid one-rerun badge lag
llm_options = api_client.LLM_OPTIONS
_widget_llm = st.session_state.get("opt_target_llm_widget")
active_llm = _widget_llm if _widget_llm in llm_options else st.session_state.get("target_llm", "Gemini")
if active_llm not in llm_options:
    active_llm = "Gemini"
st.session_state["target_llm"] = active_llm

provider_id = api_client.PROVIDER_KEY_MAP.get(active_llm, active_llm.lower())
session_llm_key = api_client.get_session_llm_key(active_llm)
saved_account_keys = {"openai": False, "gemini": False, "anthropic": False, "groq": False}
is_signed_in = bool(st.session_state.get("authenticated") and st.session_state.get("auth_token"))
if is_signed_in:
    try:
        saved_account_keys = api_client.get_saved_api_keys()
    except api_client.APIClientError:
        pass
has_key = bool(session_llm_key) or bool(saved_account_keys.get(provider_id, False))
target_badge = (
    f'<span class="po-pill po-pill-ok">Target LLM: {escape(active_llm)} · Key Ready</span>'
    if has_key
    else f'<span class="po-pill po-pill-warn">Target LLM: {escape(active_llm)} · No Session Key</span>'
)
st.markdown(
    f'<div style="margin-bottom:12px;">'
    f'{target_badge}'
    f'<span class="po-pill">Threshold: {float(st.session_state.get("quality_threshold", 70.0)):.0f}</span>'
    f'<span class="po-pill">Max Iterations: {int(st.session_state.get("max_iterations", 10))}</span>'
    f"</div>",
    unsafe_allow_html=True,
)
if not has_key:
    st.info(
        f"No API key found for **{active_llm}**. Please add your key in **API Console** before clicking Optimize."
    )

with st.container(border=True):
    st.markdown('<div class="po-card-title">Prompt Editor</div>', unsafe_allow_html=True)

    meta_c1, meta_c2, meta_c3 = st.columns([1.4, 1.4, 1.0])
    with meta_c1:
        st.session_state["prompt_name"] = st.text_input(
            "Prompt Name (optional)",
            value=st.session_state.get("prompt_name", ""),
            placeholder="e.g., Technical Article Summarizer",
        )
    with meta_c2:
        selected_llm = st.segmented_control(
            "Target LLM",
            options=llm_options,
            default=active_llm,
            key="opt_target_llm_widget",
        )
        if selected_llm:
            st.session_state["target_llm"] = selected_llm
    with meta_c3:
        categories = [
            "General",
            "Coding",
            "Education",
            "Summarization",
            "Data Analysis",
            "Creative Writing",
            "Other (Custom)",
        ]
        if st.session_state.get("task_category") not in categories:
            st.session_state["task_category"] = "General"
        st.selectbox(
            "Task Category",
            options=categories,
            key="task_category",
            accept_new_options=False,
        )
        if st.session_state["task_category"] == "Other (Custom)":
            custom_role = st.text_input(
                "Custom Role / Purpose",
                value=st.session_state.get("custom_task_role", ""),
                placeholder="Enter role or purpose, e.g., Data Scientist, Teacher, Interview Coach",
            )
            st.session_state["custom_task_role"] = custom_role
            effective_task = custom_role.strip() or "General"
        else:
            effective_task = st.session_state["task_category"]

    prompt_val = st.text_area(
        "Prompt Text",
        value=st.session_state.get("prompt", ""),
        height=210,
        placeholder="Enter the prompt you want to analyze and optimize...\nTip: You can also load a starting prompt from Prompt Templates.",
    )
    st.session_state["prompt"] = prompt_val

    # Character, word, and estimated token counters
    char_count = len(prompt_val)
    word_count = len(prompt_val.split()) if prompt_val.strip() else 0
    est_tokens = max(0, round(char_count / 4)) if prompt_val.strip() else 0

    st.markdown(
        f'<div style="margin: 6px 0 12px 0;">'
        f'<span class="po-pill">Characters: {char_count}</span>'
        f'<span class="po-pill">Words: {word_count}</span>'
        f'<span class="po-pill po-pill-accent">Est. Tokens (~4 chars/tok): {est_tokens}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    b1, b2 = st.columns([1.0, 1.0])
    analyze_clicked = b1.button("Analyze", use_container_width=True)
    optimize_clicked = b2.button("Optimize", type="primary", use_container_width=True)


def _compose_effective_prompt(base_prompt: str, examples_text: str, include_examples: bool) -> str:
    cleaned = base_prompt.strip()
    ex = examples_text.strip()
    if include_examples and ex:
        return f"{cleaned}\n\nExamples:\n{ex}"
    return cleaned


if analyze_clicked:
    if not st.session_state["prompt"].strip():
        st.warning("Please enter a prompt before clicking Analyze.")
    else:
        effective_prompt = _compose_effective_prompt(
            st.session_state["prompt"],
            st.session_state.get("examples", ""),
            st.session_state.get("include_examples", True),
        )
        with st.spinner("Running 7-dimension prompt analysis..."):
            try:
                analysis_res = api_client.analyze_prompt(
                    effective_prompt,
                    prompt_name=st.session_state.get("prompt_name", "").strip() or None,
                )
                st.session_state["analysis"] = analysis_res
                st.session_state["prompt"] = effective_prompt if st.session_state.get("include_examples") and st.session_state.get("examples", "").strip() else st.session_state["prompt"]
                pid_label = api_client.format_prompt_id(analysis_res.get("prompt_id"))
                st.success(
                    f"Analysis complete ({pid_label}). "
                    f"Overall Score: {float(analysis_res.get('overall_score', 0.0)):.1f}% ({analysis_res.get('grade', 'N/A')})."
                )
            except api_client.APIClientError as err:
                err_text = str(err)
                err_low = err_text.lower()
                if getattr(err, "status_code", None) == 502:
                    if "gemini" in err_low and ("503" in err_low or "high demand" in err_low):
                        st.error(
                            "Gemini is temporarily experiencing high demand. Your optimization could not be completed. "
                            "Please try again in a few moments or select another supported model."
                        )
                    else:
                        st.error(
                            "The selected AI provider failed to complete your optimization. "
                            "Please verify your API key in API Console or try again in a moment."
                        )
                    st.caption(f"Details: {err_text[:200]}")
                else:
                    st.error(err_text)

if optimize_clicked:
    if not st.session_state["prompt"].strip():
        st.warning("Please enter a prompt before clicking Optimize.")
    elif not has_key:
        st.error(
            f"No API key found for **{active_llm}**. Please add your key in **API Console** before clicking Optimize."
        )
    else:
        effective_prompt = _compose_effective_prompt(
            st.session_state["prompt"],
            st.session_state.get("examples", ""),
            st.session_state.get("include_examples", True),
        )
        with st.spinner("Running Bayesian Search and Gradient-Inspired Refinement..."):
            try:
                auto_analyze = st.session_state.get("settings", {}).get("auto_analyze", True)
                analysis_res = st.session_state.get("analysis")
                if auto_analyze or not analysis_res or analysis_res.get("prompt") != effective_prompt:
                    analysis_res = api_client.analyze_prompt(effective_prompt)
                    st.session_state["analysis"] = analysis_res

                opt_res = api_client.optimize_prompt(
                    prompt=effective_prompt,
                    prompt_id=analysis_res.get("prompt_id") if analysis_res else None,
                    quality_threshold=float(st.session_state.get("quality_threshold", 70.0)),
                    max_iterations=int(st.session_state.get("max_iterations", 10)),
                    model_name=st.session_state.get("target_llm", "GPT"),
                    task=effective_task,
                )
                opt_res["target_llm"] = st.session_state.get("target_llm", "GPT")
                opt_res["task_category"] = st.session_state.get("task_category", "General")
                opt_res["prompt_name"] = st.session_state.get("prompt_name", "").strip()
                opt_res["quality_threshold"] = float(st.session_state.get("quality_threshold", 85.0))
                opt_res["max_iterations"] = int(st.session_state.get("max_iterations", 10))
                opt_res["weaknesses"] = (analysis_res or {}).get("weaknesses", [])

                st.session_state["optimization"] = opt_res
                st.session_state["selected_run_id"] = opt_res.get("prompt_id")
                st.session_state["original_generation"] = None
                st.session_state["optimized_generation"] = None
                st.session_state["evaluation"] = None

                # Keep lightweight session index
                session_runs = st.session_state.get("session_runs", [])
                session_runs = [r for r in session_runs if r.get("prompt_id") != opt_res.get("prompt_id")]
                session_runs.insert(0, opt_res)
                st.session_state["session_runs"] = session_runs

                st.success(
                    f"Optimization complete (PO{opt_res.get('prompt_id')}). "
                    f"Score: {float(opt_res.get('original_score', 0.0)):.1f}% → {float(opt_res.get('optimized_score', 0.0)):.1f}%."
                )
            except api_client.APIClientError as err:
                err_text = str(err)
                err_low = err_text.lower()
                if getattr(err, "status_code", None) == 502:
                    if "gemini" in err_low and ("503" in err_low or "high demand" in err_low):
                        st.error(
                            "Gemini is temporarily experiencing high demand. Your optimization could not be completed. "
                            "Please try again in a few moments or select another supported model."
                        )
                    else:
                        st.error(
                            "The selected AI provider failed to complete your optimization. "
                            "Please verify your API key in API Console or try again in a moment."
                        )
                    st.caption(f"Details: {err_text[:200]}")
                else:
                    st.error(err_text)

# Inline Analysis Results
analysis = st.session_state.get("analysis")
if analysis:
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Prompt Quality Analysis</div>', unsafe_allow_html=True)
        overall_score = float(analysis.get("overall_score", 0.0))
        grade = str(analysis.get("grade", ""))
        threshold = max(70.0, float(st.session_state.get("quality_threshold", 70.0)))

        s_col1, s_col2, s_col3 = st.columns([1, 1, 2])
        s_col1.metric("Overall Score", f"{overall_score:.1f}%")
        s_col2.metric("Quality Grade", grade or "N/A")
        s_col3.metric("Stored Prompt ID", api_client.format_prompt_id(analysis.get("prompt_id")))

        render_verdict_banner(overall_score, threshold, grade=grade)

        left_m, right_m = st.columns([1.3, 1.0], gap="large")
        with left_m:
            st.markdown("**Heuristic Dimension Scores**")
            metrics_dict = analysis.get("metrics", {})
            for key in METRIC_LABELS:
                render_metric_bar(key, float(metrics_dict.get(key, 0.0)))
        with right_m:
            st.markdown("**Detected Weaknesses**")
            render_weaknesses_list(analysis.get("weaknesses", []))

# Unified Optimization Results Section (same window)
session_runs = st.session_state.get("session_runs", []) if is_signed_in else []
active_opt = st.session_state.get("optimization")
if session_runs or active_opt:
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        hdr_l, hdr_r = st.columns([1.6, 1.0])
        hdr_l.markdown('<div class="po-card-title">Optimization Results &amp; Optimized Prompt</div>', unsafe_allow_html=True)
        if is_signed_in and session_runs:
            run_labels = [
                f"PO{r.get('prompt_id')} · {float(r.get('optimized_score', 0.0)):.1f}% ({r.get('prompting_technique', 'Zero-Shot')})"
                for r in session_runs
            ]
            default_idx = 0
            if active_opt:
                for i, r in enumerate(session_runs):
                    if r.get("prompt_id") == active_opt.get("prompt_id"):
                        default_idx = i
                        break
            chosen_lbl = hdr_r.selectbox(
                "View Previous Run",
                options=run_labels,
                index=default_idx,
                key="opt_view_prev_run",
                label_visibility="collapsed",
            )
            active_opt = session_runs[run_labels.index(chosen_lbl)]
            st.session_state["optimization"] = active_opt
            st.session_state["selected_run_id"] = active_opt.get("prompt_id")

        if active_opt:
            orig_s = float(active_opt.get("original_score", 0.0))
            opt_s = float(active_opt.get("optimized_score", 0.0))
            delta_s = opt_s - orig_s
            tech = active_opt.get("prompting_technique", "Zero-Shot")
            tech_rationale = active_opt.get("technique_rationale", "")
            adapted_llm = active_opt.get("target_llm", active_llm)
            pid = active_opt.get("prompt_id")

            llm_used_val = active_opt.get("llm_rewriter_used")
            if llm_used_val is True:
                llm_rewrite_pill = '<span class="po-pill po-pill-ok">LLM Rewrite: Used — LLM-generated candidate accepted.</span>'
            elif llm_used_val is False:
                llm_rewrite_pill = '<span class="po-pill po-pill-warn">LLM Rewrite: Not Used — optimization relied on non-LLM candidates.</span>'
            else:
                llm_rewrite_pill = '<span class="po-pill">LLM Rewrite: Status unavailable.</span>'

            final_source = active_opt.get("selected_candidate_source") or "Not available"
            origin_source = active_opt.get("selected_candidate_origin") or "Not available"

            st.markdown(
                f'<div style="margin: 4px 0 10px 0;">'
                f'<span class="po-pill po-pill-accent">Pattern: {escape(str(tech))}</span>'
                f'<span class="po-pill">Target LLM: {escape(str(adapted_llm))}</span>'
                f'{llm_rewrite_pill}'
                f'<span class="po-pill">Final Candidate Source: {escape(str(final_source))}</span>'
                f'<span class="po-pill">Original Candidate Origin: {escape(str(origin_source))}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if tech_rationale:
                st.caption(tech_rationale)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Run ID", api_client.format_prompt_id(pid))
            m2.metric("Before → After", f"{orig_s:.1f}% → {opt_s:.1f}%", delta=f"{delta_s:+.1f}%")
            m3.metric("Technique", tech)
            m4.metric("Iterations", str(active_opt.get("iterations", 0)))

            oc1, oc2 = st.columns(2, gap="large")
            with oc1:
                st.markdown(f"**Original Prompt** (`{orig_s:.1f}%`)")
                st.text_area(
                    "Original Prompt Result",
                    value=active_opt.get("original_prompt", ""),
                    height=180,
                    disabled=True,
                    label_visibility="collapsed",
                    key="opt_res_orig_view",
                )
            with oc2:
                st.markdown(f"**Optimized Prompt** (`{opt_s:.1f}%`)")
                st.code(active_opt.get("optimized_prompt", ""), language="text")

            ab1, ab2, ab3 = st.columns([1.2, 1.0, 1.2])
            if ab1.button("Reuse Optimized Prompt", use_container_width=True, key="opt_res_reuse_btn"):
                st.session_state["prompt"] = active_opt.get("optimized_prompt", "")
                st.session_state["prompt_name"] = f"Optimized PO{pid}"
                st.rerun()
            ab2.caption("Use the copy icon in the Optimized Prompt block above.")
            if ab3.button("→ Go to Compare Models", type="primary", use_container_width=True, key="opt_res_compare_btn"):
                st.session_state["prompt"] = active_opt.get("original_prompt", "")
                st.session_state["optimization"] = active_opt
                st.session_state["target_llm"] = active_opt.get("target_llm", active_llm)
                st.session_state["selected_run_id"] = pid
                st.session_state["active_view"] = "Compare Models"
                st.rerun()
