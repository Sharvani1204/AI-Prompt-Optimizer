import os
from html import escape
import streamlit as st
from utils.ui import DEFAULT_SETTINGS, init_session_state, render_header
import api_client

init_session_state()

render_header(
    "Settings",
    "Manage default target LLM, optimization parameters, API provider status, and backend/database connectivity.",
    icon_name="settings",
)

s = st.session_state["settings"]

h1, h2 = st.columns([3.5, 1.0])
with h2:
    if st.button("Reset to Defaults", use_container_width=True):
        st.session_state["settings"] = dict(DEFAULT_SETTINGS)
        st.session_state["target_llm"] = DEFAULT_SETTINGS["default_llm"]
        st.session_state["task_category"] = DEFAULT_SETTINGS["default_category"]
        st.session_state["quality_threshold"] = DEFAULT_SETTINGS["quality_threshold"]
        st.session_state["max_iterations"] = DEFAULT_SETTINGS["max_iterations"]
        st.toast("Settings restored to defaults.")
        st.rerun()

# 1. Model Configuration & Default Target LLM
with st.container(border=True):
    st.markdown('<div class="po-card-title">Model &amp; Optimization Configuration</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="medium")
    llms = api_client.LLM_OPTIONS
    cur_llm = s.get("default_llm", "GPT")
    if cur_llm not in llms:
        cur_llm = "GPT"
    s["default_llm"] = c1.selectbox(
        "Default Target LLM",
        options=llms,
        index=llms.index(cur_llm),
        help="Sets the default LLM selected in New Optimization and LLM Comparison.",
    )

    categories = ["General", "Coding", "Education", "Summarization", "Data Analysis", "Creative Writing"]
    cur_cat = s.get("default_category", "General")
    if cur_cat not in categories:
        cur_cat = "General"
    s["default_category"] = c2.selectbox(
        "Default Task Category",
        options=categories,
        index=categories.index(cur_cat),
    )

    c3, c4 = st.columns(2, gap="medium")
    s["quality_threshold"] = float(
        c3.slider(
            "Default Quality Threshold",
            min_value=70,
            max_value=100,
            value=max(70, int(s.get("quality_threshold", 70))),
            format="%d%%",
            help="Minimum 70%. Target score threshold passed to POST /optimize.",
        )
    )
    s["max_iterations"] = int(
        c4.number_input(
            "Default Max Optimization Iterations",
            min_value=2,
            max_value=20,
            value=int(s.get("max_iterations", 10)),
            help="Maximum optimization iterations passed to POST /optimize.",
        )
    )

    # Sync active defaults to workbench state
    st.session_state["target_llm"] = s["default_llm"]
    st.session_state["quality_threshold"] = s["quality_threshold"]
    st.session_state["max_iterations"] = s["max_iterations"]

# 2. Application Preferences
with st.container(border=True):
    st.markdown('<div class="po-card-title">Application Preferences</div>', unsafe_allow_html=True)
    ap1, ap2 = st.columns(2, gap="medium")
    s["auto_analyze"] = ap1.toggle(
        "Auto-analyze prompt before running optimization",
        value=bool(s.get("auto_analyze", True)),
        help="Ensures Member 1 metrics and weaknesses are refreshed before POST /optimize.",
    )
    s["history_limit"] = int(
        ap2.number_input(
            "History Fetch Limit",
            min_value=10,
            max_value=200,
            value=int(s.get("history_limit", 50)),
            help="Number of records requested from GET /history across Dashboard, Optimization Runs, and History.",
        )
    )

st.divider()
with st.container(border=True):
    st.markdown('<div class="po-card-title">Deployment & Environment</div>', unsafe_allow_html=True)
    d1, d2 = st.columns(2)
    d1.metric("Backend API", "FastAPI (127.0.0.1:8000)")
    d2.metric("Frontend UI", "Streamlit (localhost:8501)")
    st.caption("Run `uvicorn api:app --port 8000` and `streamlit run promptopt_ui/App.py --server.port 8501` for local deployment.")
