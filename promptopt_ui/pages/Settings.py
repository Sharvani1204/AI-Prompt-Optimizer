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

# 2. API Configuration (Secrets never displayed)
with st.container(border=True):
    st.markdown('<div class="po-card-title">API Configuration</div>', unsafe_allow_html=True)
    s["api_base_url"] = st.text_input(
        "FastAPI Backend URL",
        value=str(s.get("api_base_url", api_client.DEFAULT_BASE_URL)),
        help="Base URL used by PromptOpt UI to call /analyze, /optimize, /generate, /evaluate, /feedback, and /history.",
    )

    st.caption(
        "Secret API keys are never displayed. Environment variables are checked automatically; "
        "you may optionally supply a session-only override below (stored only in memory for this browser session)."
    )

    providers = [
        ("OpenAI (GPT)", "OPENAI_API_KEY", "Supports live calls in api.py /generate when set."),
        ("Google (Gemini)", "GEMINI_API_KEY", "Detected for status; api.py currently uses simulated fallback."),
        ("Anthropic (Claude)", "ANTHROPIC_API_KEY", "Detected for status; api.py currently uses simulated fallback."),
        ("Groq / Meta (Llama)", "GROQ_API_KEY", "Detected for status; api.py currently uses simulated fallback."),
    ]
    for label, env_var, note in providers:
        has_env = bool(os.environ.get(env_var))
        has_session = bool(st.session_state.get("api_keys", {}).get(env_var)) and not (
            os.environ.get(env_var) == st.session_state.get("api_keys", {}).get(env_var)
        )
        if has_env:
            pill = '<span class="po-pill po-pill-ok">Configured via Environment</span>'
        elif st.session_state.get("api_keys", {}).get(env_var):
            pill = '<span class="po-pill po-pill-accent">Configured for Current Session</span>'
        else:
            pill = '<span class="po-pill po-pill-warn">Not Configured (Simulated Mode)</span>'

        p_c1, p_c2, p_c3 = st.columns([1.4, 1.8, 0.7])
        with p_c1:
            st.markdown(f"**{escape(label)}**<br>{pill}", unsafe_allow_html=True)
            st.caption(note)
        with p_c2:
            # Never populate input value with existing secret
            new_key = st.text_input(
                f"Session Override ({env_var})",
                value="",
                type="password",
                placeholder="Enter key to set for current session (not displayed)...",
                key=f"override_{env_var}",
            )
            if new_key.strip():
                st.session_state["api_keys"][env_var] = new_key.strip()
        with p_c3:
            st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
            if st.button("Clear Session Key", key=f"clear_{env_var}", use_container_width=True):
                st.session_state["api_keys"][env_var] = os.environ.get(env_var, "")
                st.toast(f"Cleared session override for {env_var}.")
                st.rerun()

# 3. Application Preferences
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

# 4. Database & Backend Connection Status
with st.container(border=True):
    st.markdown('<div class="po-card-title">Database &amp; Backend Connection Status</div>', unsafe_allow_html=True)
    if st.button("Refresh Connection Status", type="primary"):
        st.rerun()

    st1, st2 = st.columns(2, gap="large")
    with st1:
        st.markdown("**FastAPI Backend (`/health`)**")
        try:
            health = api_client.check_health()
            st.markdown(
                f'<span class="po-pill po-pill-ok">Connected · {escape(str(health.get("status", "ok")).upper())}</span>',
                unsafe_allow_html=True,
            )
            st.caption(f"Service: {health.get('service')} v{health.get('version')}")
            mods = health.get("member_modules", {})
            if mods:
                st.markdown(
                    ", ".join(f"`{k}: {v}`" for k, v in mods.items())
                )
        except api_client.APIClientError as exc:
            st.markdown('<span class="po-pill po-pill-error">Disconnected</span>', unsafe_allow_html=True)
            st.error(str(exc))

    with st2:
        st.markdown("**SQLite Database (`promptopt.db`)**")
        db_info = api_client.check_db_status()
        if db_info["connected"]:
            st.markdown('<span class="po-pill po-pill-ok">Connected</span>', unsafe_allow_html=True)
            st.caption(f"Path: `{db_info['path']}`")
            counts = db_info.get("counts", {})
            if counts:
                for tbl, cnt in counts.items():
                    st.markdown(f"- `{tbl}`: **{cnt}** record(s)")
            else:
                st.caption("Connected, no tables initialized yet.")
        else:
            st.markdown('<span class="po-pill po-pill-warn">Unavailable</span>', unsafe_allow_html=True)
            st.caption(db_info.get("error") or "Database not reachable.")


st.divider()
with st.container(border=True):
    st.markdown('<div class="po-card-title">Deployment & Environment</div>', unsafe_allow_html=True)
    d1, d2 = st.columns(2)
    d1.metric("Backend API", "FastAPI (127.0.0.1:8000)")
    d2.metric("Frontend UI", "Streamlit (localhost:8501)")
    st.caption("Run `uvicorn api:app --port 8000` and `streamlit run promptopt_ui/App.py --server.port 8501` for local deployment.")
