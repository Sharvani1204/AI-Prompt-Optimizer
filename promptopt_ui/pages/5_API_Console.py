import os
import streamlit as st
from utils.ui import render_header
import api_client

render_header(
    "API Console",
    "Configure backend URL, manage provider & custom session API keys, and inspect persistence status.",
    icon_name="terminal-square",
)

# 1. Top: API Configuration & Provider Keys
with st.container(border=True):
    st.markdown('<div class="po-card-title">API Configuration & Provider Keys</div>', unsafe_allow_html=True)
    s = st.session_state.setdefault("settings", {})
    s["api_base_url"] = st.text_input(
        "FastAPI Backend URL",
        value=str(s.get("api_base_url", api_client.DEFAULT_BASE_URL)),
    )

    for label, env_var in [
        ("OpenAI (GPT)", "OPENAI_API_KEY"),
        ("Google (Gemini)", "GEMINI_API_KEY"),
        ("Anthropic (Claude)", "ANTHROPIC_API_KEY"),
        ("Groq / Meta (Llama)", "GROQ_API_KEY"),
    ]:
        has_key = bool(st.session_state.get("api_keys", {}).get(env_var) or os.environ.get(env_var))
        pill = '<span class="po-pill po-pill-ok">Configured</span>' if has_key else '<span class="po-pill po-pill-warn">Simulated</span>'
        c1, c2, c3 = st.columns([1.2, 2.0, 0.8])
        c1.markdown(f"**{label}**<br>{pill}", unsafe_allow_html=True)
        val = c2.text_input(f"Session Override ({env_var})", value="", type="password", placeholder="Enter key...", key=f"console_ov_{env_var}")
        if val.strip():
            st.session_state.setdefault("api_keys", {})[env_var] = val.strip()
        if c3.button("Clear", key=f"console_clr_{env_var}", use_container_width=True):
            st.session_state.setdefault("api_keys", {})[env_var] = os.environ.get(env_var, "")
            st.rerun()

# 2. Top: Add an API Key
with st.container(border=True):
    st.markdown('<div class="po-card-title">Add an API Key</div>', unsafe_allow_html=True)
    custom_keys = st.session_state.setdefault("custom_api_keys", {})
    ak1, ak2, ak3 = st.columns([1.3, 1.8, 0.7])
    k_name = ak1.text_input("Provider / Key Name", placeholder="e.g. Mistral or CUSTOM_API_KEY", key="custom_key_name")
    k_val = ak2.text_input("API Key", type="password", placeholder="sk-...", key="custom_key_val")
    ak3.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
    if ak3.button("Add Key", type="primary", use_container_width=True):
        if k_name.strip() and k_val.strip():
            custom_keys[k_name.strip()] = k_val.strip()
            st.toast(f"Added session key for {k_name.strip()}.")
            st.rerun()
        else:
            st.error("Enter both a key name and API key.")

    for cname, cval in list(custom_keys.items()):
        masked = f"{cval[:4]}...{cval[-4:]}" if len(cval) > 8 else "••••••••"
        r1, r2, r3 = st.columns([1.5, 1.5, 0.6])
        r1.markdown(f"**{cname}** (`{masked}`)")
        r2.markdown('<span class="po-pill po-pill-accent">Configured (Session)</span>', unsafe_allow_html=True)
        if r3.button("Remove", key=f"rm_custom_{cname}", use_container_width=True):
            del custom_keys[cname]
            st.rerun()

# 3. Bottom: Status & Schema Cards
b1, b2, b3 = st.columns(3, gap="medium")
with b1:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Backend Endpoint Configuration</div>', unsafe_allow_html=True)
        st.code(f"Base URL: {api_client.get_base_url()}\nMock Mode (USE_MOCKS): {api_client.USE_MOCKS}", language="text")
        if st.button("Ping /health", use_container_width=True):
            try:
                h = api_client.check_health()
                st.success(f"Connected ({h.get('status', 'ok')})")
            except api_client.APIClientError as err:
                st.error(str(err))

with b2:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Provider Key Status (Secrets Hidden)</div>', unsafe_allow_html=True)
        for pname, env_k in [("GPT (OpenAI)", "OPENAI_API_KEY"), ("Gemini (Google)", "GEMINI_API_KEY"), ("Claude (Anthropic)", "ANTHROPIC_API_KEY"), ("Llama (Groq)", "GROQ_API_KEY")]:
            is_set = bool(st.session_state.get("api_keys", {}).get(env_k) or os.environ.get(env_k))
            p_html = '<span class="po-pill po-pill-ok">Set</span>' if is_set else '<span class="po-pill po-pill-warn">Not Set (Simulated)</span>'
            st.markdown(f"{pname}: {p_html}", unsafe_allow_html=True)

with b3:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">SQLite Persistence Schema</div>', unsafe_allow_html=True)
        db_info = api_client.check_db_status()
        counts = db_info.get("counts", {})
        for tbl in ("prompts", "optimized_prompts", "responses", "feedbacks"):
            st.markdown(f"- `{tbl}`: **{counts.get(tbl, 0)}** row(s)")
