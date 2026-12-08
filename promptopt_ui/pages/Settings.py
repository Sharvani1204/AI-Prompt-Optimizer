import streamlit as st
from utils.ui import render_header, DEFAULT_SETTINGS, init_session_state

init_session_state()
render_header("Application Settings", "Configure default LLM parameters, API providers, budgets, and privacy.")

s = st.session_state["settings"]

col_h1, col_h2 = st.columns([4, 1])
with col_h2:
    if st.button("Reset to Defaults"):
        st.session_state["settings"] = dict(DEFAULT_SETTINGS)
        st.toast("Settings reset to defaults.")
        st.rerun()

tab1, tab2, tab3, tab4 = st.tabs(["Models & Parameters", "API & Providers", "Budgets & Limits", "Data & Privacy"])

with tab1:
    with st.container(border=True):
        c1, c2 = st.columns(2)
        llms = ["GPT", "Gemini", "Claude", "Llama"]
        s["default_llm"] = c1.selectbox("Default Target LLM", llms, index=llms.index(s["default_llm"]))
        s["max_tokens"] = c2.number_input("Max Tokens", 64, 16384, int(s["max_tokens"]), help="Maximum tokens per generation.")

        c3, c4 = st.columns(2)
        s["temperature"] = c3.slider("Temperature", 0.0, 1.5, float(s["temperature"]), 0.05, help="Controls randomness; lower is more deterministic.")
        s["top_p"] = c4.slider("Top-P", 0.1, 1.0, float(s["top_p"]), 0.05, help="Nucleus sampling probability mass.")

        c5, c6 = st.columns(2)
        s["frequency_penalty"] = c5.slider("Frequency Penalty", -2.0, 2.0, float(s["frequency_penalty"]), 0.1)
        s["presence_penalty"] = c6.slider("Presence Penalty", -2.0, 2.0, float(s["presence_penalty"]), 0.1)

        s["stop_sequences"] = st.text_input("Stop Sequences (comma-separated)", value=s["stop_sequences"])

        st.divider()
        b1, b2, b3 = st.columns(3)
        s["tau"] = b1.slider("Quality Threshold (tau)", 40, 95, int(s["tau"]))
        s["call_budget"] = b2.number_input("Bayesian Call Budget", 1, 50, int(s["call_budget"]))
        s["target_score"] = b3.slider("Target Score", 50, 100, int(s["target_score"]))

        # Sync defaults to active workbench state
        st.session_state["target_llm"] = s["default_llm"]
        st.session_state["tau"] = s["tau"]
        st.session_state["call_budget"] = s["call_budget"]
        st.session_state["target_score"] = s["target_score"]

with tab2:
    providers = [
        ("OpenAI (GPT)", "OPENAI_API_KEY"),
        ("Google (Gemini)", "GEMINI_API_KEY"),
        ("Anthropic (Claude)", "ANTHROPIC_API_KEY"),
        ("Groq / Meta (Llama)", "GROQ_API_KEY"),
    ]
    for label, env_key in providers:
        with st.container(border=True):
            cur_val = st.session_state["api_keys"].get(env_key, "")
            status_pill = '<span class="po-pill po-pill-ok">Connected</span>' if cur_val else '<span class="po-pill po-pill-warn">Missing</span>'
            st.markdown(f"**{label}** {status_pill}", unsafe_allow_html=True)
            new_val = st.text_input(f"{env_key}", value=cur_val, type="password", placeholder="sk-...4f9a", key=f"input_{env_key}")
            st.session_state["api_keys"][env_key] = new_val

    st.multiselect("Fallback Model Routing Order", ["GPT", "Gemini", "Claude", "Llama"], default=s["fallback_order"])

with tab3:
    with st.container(border=True):
        s["per_run_token_cap"] = st.number_input("Per-Run Token Cap", 500, 50000, int(s["per_run_token_cap"]))
        s["monthly_spend_cap"] = st.number_input("Monthly Spend Cap ($)", 1.0, 500.0, float(s["monthly_spend_cap"]))
        s["hard_stop_budget"] = st.toggle("Hard-stop optimization when cap is reached (off = warning only)", value=s["hard_stop_budget"])

with tab4:
    with st.container(border=True):
        s["persist_history"] = st.toggle("Persist optimization history to local SQLite", value=s["persist_history"])
        s["redact_pii"] = st.toggle("Enable PII / sensitive-input redaction before sending to LLM", value=s["redact_pii"])
