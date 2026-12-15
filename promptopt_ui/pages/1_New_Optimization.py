from html import escape
import streamlit as st
from utils.ui import PALETTE, init_session_state, render_header, render_stepper
from components import METRIC_LABELS, render_metric_bar, render_verdict_banner, render_weaknesses_list
import api_client

init_session_state()

render_header(
    "New Optimization",
    "Analyze prompt structure across 7 heuristic dimensions and run Bayesian Search + Gradient-Inspired Refinement.",
    icon_name="wand-sparkles",
)
render_stepper(active_stage=1)

# Top configuration status strip
active_llm = st.session_state.get("target_llm", "GPT")
env_var = api_client.PROVIDER_ENV_MAP.get(active_llm, "")
has_key = bool(st.session_state.get("api_keys", {}).get(env_var, ""))
key_badge = (
    '<span class="po-pill po-pill-ok">API Key Configured</span>'
    if has_key
    else '<span class="po-pill po-pill-warn">No Live Key (Simulated LLM Mode)</span>'
)
st.markdown(
    f'<div style="margin-bottom:12px;">'
    f'<span class="po-pill po-pill-accent">Target LLM: {escape(active_llm)}</span>'
    f'{key_badge}'
    f'<span class="po-pill">Threshold: {float(st.session_state.get("quality_threshold", 85.0)):.0f}</span>'
    f'<span class="po-pill">Max Iterations: {int(st.session_state.get("max_iterations", 10))}</span>'
    f"</div>",
    unsafe_allow_html=True,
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
        llm_options = api_client.LLM_OPTIONS
        cur_llm = active_llm if active_llm in llm_options else "GPT"
        selected_llm = st.segmented_control(
            "Target LLM",
            options=llm_options,
            default=cur_llm,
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
        ]
        cur_cat = st.session_state.get("task_category", "General")
        if cur_cat not in categories:
            cur_cat = "General"
        st.session_state["task_category"] = st.selectbox(
            "Task Category",
            options=categories,
            index=categories.index(cur_cat),
        )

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

    with st.expander("Few-Shot Examples & Optimization Settings", expanded=bool(st.session_state.get("examples", "").strip())):
        st.session_state["examples"] = st.text_area(
            "Few-Shot Examples (Optional)",
            value=st.session_state.get("examples", ""),
            height=95,
            placeholder="Input: ...\nOutput: ...",
        )
        st.session_state["include_examples"] = st.checkbox(
            "Append few-shot examples to the prompt during analysis and optimization",
            value=bool(st.session_state.get("include_examples", True)),
        )
        set1, set2 = st.columns(2)
        st.session_state["quality_threshold"] = float(
            set1.slider(
                "Quality Threshold (Early Stop Target)",
                min_value=40,
                max_value=95,
                value=int(st.session_state.get("quality_threshold", 85)),
                help="Passed to POST /optimize as quality_threshold.",
            )
        )
        st.session_state["max_iterations"] = int(
            set2.number_input(
                "Max Optimization Iterations",
                min_value=2,
                max_value=20,
                value=int(st.session_state.get("max_iterations", 10)),
                help="Passed to POST /optimize as max_iterations.",
            )
        )

    b1, b2, b3, b4 = st.columns([1.2, 1.4, 0.9, 1.1])
    analyze_clicked = b1.button("Analyze", use_container_width=True)
    optimize_clicked = b2.button("Optimize", type="primary", use_container_width=True)
    clear_clicked = b3.button("Clear", use_container_width=True)
    tpl_clicked = b4.button("Browse Templates", use_container_width=True)

if tpl_clicked:
    st.session_state["active_view"] = "Prompt Templates"
    st.rerun()

if clear_clicked:
    st.session_state.update(
        {
            "prompt_name": "",
            "prompt": "",
            "examples": "",
            "analysis": None,
            "optimization": None,
            "original_generation": None,
            "optimized_generation": None,
            "evaluation": None,
        }
    )
    st.rerun()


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
                analysis_res = api_client.analyze_prompt(effective_prompt)
                st.session_state["analysis"] = analysis_res
                st.session_state["prompt"] = effective_prompt if st.session_state.get("include_examples") and st.session_state.get("examples", "").strip() else st.session_state["prompt"]
                st.success(
                    f"Analysis complete (Prompt #{analysis_res.get('prompt_id')}). "
                    f"Overall Score: {float(analysis_res.get('overall_score', 0.0)):.1f}/100 ({analysis_res.get('grade', 'N/A')})."
                )
            except api_client.APIClientError as err:
                st.error(str(err))

if optimize_clicked:
    if not st.session_state["prompt"].strip():
        st.warning("Please enter a prompt before clicking Optimize.")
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
                    quality_threshold=float(st.session_state.get("quality_threshold", 85.0)),
                    max_iterations=int(st.session_state.get("max_iterations", 10)),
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

                st.session_state["active_view"] = "Optimization Runs"
                st.rerun()
            except api_client.APIClientError as err:
                st.error(str(err))

# Inline Analysis Results
analysis = st.session_state.get("analysis")
if analysis:
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Prompt Quality Analysis (Member 1 Engine)</div>', unsafe_allow_html=True)
        overall_score = float(analysis.get("overall_score", 0.0))
        grade = str(analysis.get("grade", ""))
        threshold = float(st.session_state.get("quality_threshold", 85.0))

        s_col1, s_col2, s_col3 = st.columns([1, 1, 2])
        s_col1.metric("Overall Score", f"{overall_score:.1f} / 100")
        s_col2.metric("Quality Grade", grade or "N/A")
        s_col3.metric("Stored Prompt ID", f"#{analysis.get('prompt_id', 'N/A')}")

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
