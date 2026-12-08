import runpy
from pathlib import Path
import streamlit as st
from utils.ui import inject_ui
from components import render_metric_bar, render_verdict_banner, METRIC_LABELS
import api_client

st.set_page_config(page_title="PromptOpt Workbench", layout="wide")
inject_ui()

PROVIDER_ENV = {"GPT": "OPENAI_API_KEY", "Gemini": "GEMINI_API_KEY", "Claude": "ANTHROPIC_API_KEY", "Llama": "GROQ_API_KEY"}
PRESETS = {
    "Code Review": "Review this Python function for bugs, edge cases, and time complexity. Suggest a cleaner refactor.",
    "Summarization": "Summarize the following technical article into 3 bullet points for an engineering manager.",
    "JSON Extraction": "Extract name, email, and company from the text below. Return valid JSON only.",
}


@st.fragment
def _composer_input_fragment() -> None:
    prompt_val = st.text_area(
        "Prompt",
        value=st.session_state["prompt"],
        height=120,
        placeholder="Ask PromptOpt to analyze, score, and optimize your prompt...",
        label_visibility="collapsed",
    )
    st.session_state["prompt"] = prompt_val
    chars = len(prompt_val)
    st.markdown(
        f'<div style="margin-bottom:8px;">'
        f'<span class="po-pill">Characters: {chars}</span>'
        f'<span class="po-pill po-pill-accent">Estimated tokens: {max(0, round(chars / 4))}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_dashboard() -> None:
    # 1. Clean Top Status Bar
    active_llm = st.session_state["target_llm"]
    has_key = bool(st.session_state["api_keys"].get(PROVIDER_ENV.get(active_llm, ""), ""))
    status_cls = "po-pill-ok" if has_key else "po-pill-warn"
    status_txt = "API Connected" if has_key else "Key Missing (Simulated)"
    st.markdown(
        f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">'
        f'<div><span class="po-pill po-pill-accent">Active LLM: {active_llm}</span>'
        f'<span class="po-pill {status_cls}">{status_txt}</span></div>'
        f'<span class="mono" style="font-size:12px; color:#64748B;">tau={st.session_state["tau"]} · budget={st.session_state["call_budget"]}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # 2. Hero Greeting & Prompt Composer
    st.markdown(
        '<div class="po-hero"><h1>PromptOpt Workbench</h1>'
        '<p>Analyze prompt quality, run Bayesian + text-feedback optimization, and benchmark across LLMs.</p></div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        _composer_input_fragment()

        c1, c2 = st.columns([2.2, 1.0])
        with c1:
            target_llm = st.segmented_control("Target LLM", options=["GPT", "Gemini", "Claude", "Llama"], default=active_llm)
            if target_llm:
                st.session_state["target_llm"] = target_llm
        with c2:
            cats = ["General", "Code Generation", "Summarization", "Data Extraction", "Reasoning"]
            cur_cat = st.session_state["task_category"] if st.session_state["task_category"] in cats else "General"
            st.session_state["task_category"] = st.selectbox("Task Category", options=cats, index=cats.index(cur_cat))

        with st.expander("Few-Shot Examples & Settings"):
            st.session_state["examples"] = st.text_area("Examples", value=st.session_state["examples"], height=60, placeholder="Input -> Output examples...")
            s1, s2, s3 = st.columns(3)
            st.session_state["tau"] = s1.slider("Threshold tau", 40, 95, int(st.session_state["tau"]))
            st.session_state["call_budget"] = s2.number_input("Call budget", 1, 50, int(st.session_state["call_budget"]))
            st.session_state["target_score"] = s3.slider("Target score", 50, 100, int(st.session_state["target_score"]))

        b1, b2, b3 = st.columns([1.2, 1.5, 0.8])
        analyze_clicked = b1.button("Analyze", use_container_width=True)
        optimize_clicked = b2.button("Optimize", type="primary", use_container_width=True)
        clear_clicked = b3.button("Clear", use_container_width=True)

        if clear_clicked:
            st.session_state.update({"prompt": "", "examples": "", "analysis": None, "optimization": None})
            st.rerun()

        if analyze_clicked and st.session_state["prompt"].strip():
            with st.spinner("Analyzing prompt..."):
                try:
                    st.session_state["analysis"] = api_client.analyze_prompt(st.session_state["prompt"], st.session_state["task_category"])
                except api_client.APIClientError as err:
                    st.error(str(err))

        if optimize_clicked and st.session_state["prompt"].strip():
            with st.spinner("Running Bayesian optimization..."):
                try:
                    st.session_state["analysis"] = api_client.analyze_prompt(st.session_state["prompt"], st.session_state["task_category"])
                    st.session_state["optimization"] = api_client.optimize_prompt(
                        prompt=st.session_state["prompt"], target_llm=st.session_state["target_llm"],
                        task_category=st.session_state["task_category"], tau=st.session_state["tau"],
                        call_budget=st.session_state["call_budget"], target_score=st.session_state["target_score"],
                        examples=st.session_state["examples"],
                    )
                    st.session_state["active_view"] = "Optimization Run"
                    st.rerun()
                except api_client.APIClientError as err:
                    st.error(str(err))

    # Inline Analysis Results (if analyzed)
    analysis = st.session_state.get("analysis")
    if analysis:
        with st.container(border=True):
            st.markdown('<div class="po-card-title">Prompt Analysis</div>', unsafe_allow_html=True)
            score = float(analysis.get("score", 0.0))
            render_verdict_banner(score, st.session_state["tau"])
            m_cols = st.columns(2)
            for idx, key in enumerate(METRIC_LABELS):
                with m_cols[idx % 2]:
                    render_metric_bar(key, float(analysis.get("metrics", {}).get(key, 0.0)))

    # 3. Modules & Functions Overview Grid
    g1, g2, g3, g4 = st.columns(4)
    with g1:
        with st.container(border=True):
            st.markdown("**Optimization Run**")
            st.caption("Bayesian search + text-feedback iterative refinement.")
            if st.button("Open Optimizer", key="card_opt", use_container_width=True):
                st.session_state["active_view"] = "Optimization Run"
                st.rerun()
    with g2:
        with st.container(border=True):
            st.markdown("**Multi-LLM Compare**")
            st.caption("Side-by-side quality, latency, and token cost.")
            if st.button("Open Compare", key="card_cmp", use_container_width=True):
                st.session_state["active_view"] = "Compare"
                st.rerun()
    with g3:
        with st.container(border=True):
            st.markdown("**History & Presets**")
            st.caption("Load past runs or test with a preset template.")
            p_choice = st.selectbox("Preset", ["Select preset..."] + list(PRESETS.keys()), label_visibility="collapsed")
            if p_choice != "Select preset...":
                st.session_state["prompt"] = PRESETS[p_choice]
                st.rerun()
    with g4:
        with st.container(border=True):
            st.markdown("**API Console**")
            st.caption("Test endpoints, inspect JSON, and check guardrails.")
            if st.button("Open Console", key="card_api", use_container_width=True):
                st.session_state["active_view"] = "API Console"
                st.rerun()

    # 4. Live Snapshot Strip
    s1, s2, s3 = st.columns(3)
    s1.metric("Avg Quality Score", "82.4 / 100", "+18.2 lift")
    s2.metric("Estimated Token Savings", "24.5%", "incl. opt. cost")
    s3.metric("Remaining Budget", "$18.40", "of $25.00 cap")


BASE_DIR = Path(__file__).parent
VIEW_DISPATCH = {
    "Dashboard": render_dashboard,
    "Optimization Run": lambda: runpy.run_path(str(BASE_DIR / "pages" / "2_Optimization_Run.py"), run_name="__main__"),
    "Compare": lambda: runpy.run_path(str(BASE_DIR / "pages" / "3_Compare.py"), run_name="__main__"),
    "History": lambda: runpy.run_path(str(BASE_DIR / "pages" / "4_History.py"), run_name="__main__"),
    "API Console": lambda: runpy.run_path(str(BASE_DIR / "pages" / "5_API_Console.py"), run_name="__main__"),
    "Settings": lambda: runpy.run_path(str(BASE_DIR / "pages" / "Settings.py"), run_name="__main__"),
    "Profile": lambda: runpy.run_path(str(BASE_DIR / "pages" / "Profile.py"), run_name="__main__"),
}

VIEW_DISPATCH.get(st.session_state["active_view"], render_dashboard)()
