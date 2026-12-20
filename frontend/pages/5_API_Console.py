import os
import streamlit as st
from utils.ui import render_header
import api_client

render_header(
    "API Status",
    "Configure backend URL, manage session-only BYOK provider API keys, and inspect persistence status.",
    icon_name="terminal-square",
)

# 1. Top: API Configuration & Provider Keys (Pure BYOK session model)
with st.container(border=True):
    st.markdown('<div class="po-card-title">API Configuration & Provider Keys</div>', unsafe_allow_html=True)
    s = st.session_state.setdefault("settings", {})
    s["api_base_url"] = st.text_input(
        "FastAPI Backend URL",
        value=str(s.get("api_base_url", api_client.DEFAULT_BASE_URL)),
    )

    is_signed_in = bool(st.session_state.get("authenticated") and st.session_state.get("auth_token"))
    saved_account_keys = {"openai": False, "gemini": False, "anthropic": False, "groq": False}
    if is_signed_in:
        try:
            saved_account_keys = api_client.get_saved_api_keys()
        except api_client.APIClientError:
            pass

    def _clear_provider_key(pid: str, widget_key: str) -> None:
        st.session_state.setdefault(
            "session_api_keys", {"openai": "", "gemini": "", "anthropic": "", "groq": ""}
        )[pid] = ""
        st.session_state[widget_key] = ""

    session_keys = st.session_state.setdefault(
        "session_api_keys", {"openai": "", "gemini": "", "anthropic": "", "groq": ""}
    )
    for label, provider_id in [
        ("OpenAI (GPT)", "openai"),
        ("Google (Gemini)", "gemini"),
        ("Anthropic (Claude)", "anthropic"),
        ("Groq / Meta (Llama)", "groq"),
    ]:
        input_key = f"console_ov_{provider_id}"
        has_session = bool(session_keys.get(provider_id, "").strip())
        has_account = bool(saved_account_keys.get(provider_id, False))
        if is_signed_in and has_account:
            pill = '<span class="po-pill po-pill-ok">Saved to Account</span>'
        elif has_session:
            pill = '<span class="po-pill po-pill-ok">Session Key Active (clears on exit)</span>'
        else:
            pill = '<span class="po-pill po-pill-warn">Simulated</span>'

        c1, c2, c3, c4 = st.columns([1.3, 1.8, 0.55, 0.55])
        c1.markdown(f"**{label}**<br>{pill}", unsafe_allow_html=True)
        entered_val = c2.text_input(
            f"API Key ({provider_id})",
            value=session_keys.get(provider_id, ""),
            type="password",
            placeholder="Saved on account (enter to replace)" if (is_signed_in and has_account) else "Enter key...",
            key=input_key,
        )
        c3.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
        if c3.button("Save", key=f"console_save_{provider_id}", type="primary", use_container_width=True):
            cleaned = (entered_val or "").strip()
            if not cleaned:
                st.warning(f"Enter an API key for {label} before clicking Save.")
            elif is_signed_in:
                try:
                    api_client.save_user_api_key(provider_id, cleaned)
                    session_keys[provider_id] = cleaned
                    st.toast(f"Saved {label} key encrypted to your account.")
                    st.rerun()
                except api_client.APIClientError as err:
                    st.error(f"Could not save key: {err}")
            else:
                session_keys[provider_id] = cleaned
                st.toast(f"{label} session key active (clears on exit).")
                st.rerun()
        c4.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
        if c4.button("Clear", key=f"console_clr_{provider_id}", use_container_width=True):
            if is_signed_in:
                try:
                    api_client.delete_user_api_key(provider_id)
                except api_client.APIClientError as err:
                    st.error(f"Could not delete saved key: {err}")
            _clear_provider_key(provider_id, input_key)
            st.toast(f"Cleared {label} key.")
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
        for pname, pid in [("GPT (OpenAI)", "openai"), ("Gemini (Google)", "gemini"), ("Claude (Anthropic)", "anthropic"), ("Llama (Groq)", "groq")]:
            is_account = is_signed_in and bool(saved_account_keys.get(pid, False))
            is_sess = bool(session_keys.get(pid, "").strip())
            if is_account:
                p_html = '<span class="po-pill po-pill-ok">Saved to Account</span>'
            elif is_sess:
                p_html = '<span class="po-pill po-pill-ok">Session Key Active</span>'
            else:
                p_html = '<span class="po-pill po-pill-warn">Simulated</span>'
            st.markdown(f"{pname}: {p_html}", unsafe_allow_html=True)

with b3:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">SQLite Persistence Schema</div>', unsafe_allow_html=True)
        db_info = api_client.check_db_status()
        counts = db_info.get("counts", {})
        for tbl in ("prompts", "optimized_prompts", "responses", "feedbacks"):
            st.markdown(f"- `{tbl}`: **{counts.get(tbl, 0)}** row(s)")
