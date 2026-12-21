import time
import streamlit as st
from utils.ui import lucide_icon, render_header
import api_client

PROVIDERS = [
    {
        "id": "openai",
        "label": "GPT",
        "name": "OpenAI (GPT)",
        "description": "High-capability reasoning and structured writing models.",
        "icon": "cpu",
        "placeholder": "sk-...",
    },
    {
        "id": "gemini",
        "label": "Gemini",
        "name": "Google Gemini",
        "description": "Fast multimodal models with strong long-context handling.",
        "icon": "zap",
        "placeholder": "AIza...",
    },
    {
        "id": "anthropic",
        "label": "Claude",
        "name": "Anthropic (Claude)",
        "description": "Thoughtful instruction-following and structured XML support.",
        "icon": "shield-check",
        "placeholder": "sk-ant-...",
    },
    {
        "id": "groq",
        "label": "Llama",
        "name": "Groq / Meta (Llama)",
        "description": "Ultra-fast inference powered by open-weight Llama models.",
        "icon": "activity",
        "placeholder": "gsk_...",
    },
]

# Scoped AI Provider Connection Center styling using PromptOpt palette
st.markdown(
    """
    <style>
    .po-conn-summary {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
        margin: 8px 0 14px 0;
    }
    .po-conn-stat {
        background: #FFFFFF;
        border: 1px solid #DCE3EC;
        border-radius: 12px;
        padding: 12px 16px;
    }
    .po-conn-stat-label {
        font-size: 12px;
        font-weight: 600;
        color: #667085;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .po-conn-stat-val {
        font-size: 22px;
        font-weight: 700;
        color: #142B4A;
        margin-top: 2px;
    }
    .po-prov-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 6px;
    }
    .po-prov-title-wrap {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .po-prov-icon {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: #F3F6FA;
        border: 1px solid #DCE3EC;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .po-prov-name {
        font-size: 15px;
        font-weight: 700;
        color: #1D2939;
        margin: 0;
    }
    .po-prov-desc {
        font-size: 12.5px;
        color: #667085;
        margin: 2px 0 10px 0;
    }
    .po-conn-sec-note {
        font-size: 12.5px;
        color: #667085;
        background: #FFFFFF;
        border: 1px solid #DCE3EC;
        border-left: 3px solid #356FA8;
        border-radius: 8px;
        padding: 10px 14px;
        margin-top: 12px;
    }
    .po-badge-verified { background: #ECFDF3; color: #027A48; border: 1px solid #ABEFC6; }
    .po-badge-saved { background: #EFF8FF; color: #175CD3; border: 1px solid #B2DDFF; }
    .po-badge-error { background: #FEF3F2; color: #B42318; border: 1px solid #FECDCA; }
    .po-badge-off { background: #F2F4F7; color: #475467; border: 1px solid #DCE3EC; }
    .po-conn-badge {
        display: inline-flex;
        align-items: center;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11.5px;
        font-weight: 600;
        white-space: nowrap;
    }
    @media (max-width: 900px) {
        .po-conn-summary { grid-template-columns: 1fr; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

render_header(
    "AI Provider Connections",
    "Connect your preferred AI providers using your own API keys to power prompt optimization.",
    icon_name="shield-check",
)

is_signed_in = bool(st.session_state.get("authenticated") and st.session_state.get("auth_token"))
saved_account_detail = {p["id"]: {"configured": False, "masked_key": None} for p in PROVIDERS}
if is_signed_in:
    try:
        saved_account_detail = api_client.get_saved_api_keys_detail()
    except api_client.APIClientError:
        pass

session_keys = st.session_state.setdefault(
    "session_api_keys", {"openai": "", "gemini": "", "anthropic": "", "groq": ""}
)
verified_map = st.session_state.setdefault("provider_verified_status", {})
error_map = st.session_state.setdefault("provider_error_msg", {})
# Auto-clear expired error banners (10s TTL)
_now_ts = time.time()
for _ep_pid in list(error_map.keys()):
    _entry = error_map[_ep_pid]
    if isinstance(_entry, dict) and _now_ts >= float(_entry.get("expires_at", 0)):
        error_map.pop(_ep_pid, None)
update_open = st.session_state.setdefault("provider_update_open", {})
confirm_disconnect = st.session_state.setdefault("provider_confirm_disconnect", {})


def _set_provider_error(pid: str, msg: str, ttl_s: float = 10.0) -> None:
    error_map[pid] = {"message": msg, "expires_at": time.time() + ttl_s}


def _get_provider_error(pid: str) -> str:
    entry = error_map.get(pid)
    if isinstance(entry, dict):
        return str(entry.get("message", ""))
    return str(entry) if entry else ""


def _is_connected(pid: str) -> bool:
    if is_signed_in and saved_account_detail.get(pid, {}).get("configured"):
        return True
    return bool(session_keys.get(pid, "").strip())


def _mask_local(key: str) -> str:
    k = (key or "").strip()
    if not k:
        return ""
    if len(k) <= 8:
        return k[:1] + "••••••" + k[-1:] if len(k) > 2 else "••••••••"
    return f"{k[:4]}••••••••{k[-4:]}"


def _test_provider_key(label: str, api_key: str | None, provider_id: str = "") -> tuple[bool, str]:
    """Validate a key via /users/api-keys/{provider}/test when signed in, or /generate in Guest Mode."""
    if is_signed_in and provider_id:
        try:
            res = api_client.test_user_api_key(provider_id, api_key=api_key)
            if isinstance(res, dict) and res.get("status") == "CONNECTED":
                return True, str(res.get("message") or "Connection verified successfully.")
            msg = str(res.get("message") or "Unable to validate connection with the provider.") if isinstance(res, dict) else "Validation failed."
            return False, msg
        except api_client.APIClientError as exc:
            return False, str(exc)

    try:
        res = api_client.generate_response(
            prompt="Reply with OK.",
            model_name=label,
            is_optimized=False,
            api_key=api_key,
        )
        if res.get("is_simulated"):
            return False, "No live API key was accepted for this provider."
        return True, "Connection verified successfully."
    except api_client.APIClientError as exc:
        msg = str(exc)
        low = msg.lower()
        if "401" in low or "403" in low or "invalid" in low or "auth" in low or "key" in low:
            return False, "Invalid API key or insufficient permissions. Please double-check your key."
        if "429" in low or "quota" in low or "rate" in low:
            return False, "Rate limit or quota exceeded for this API key."
        if "timeout" in low or "connect" in low:
            return False, "Network error while contacting the provider. Please try again."
        return False, f"Provider validation failed: {msg[:160]}"


connected_count = sum(1 for p in PROVIDERS if _is_connected(p["id"]))
available_count = len(PROVIDERS)

st.markdown(
    f"""
    <div class="po-conn-summary">
        <div class="po-conn-stat">
            <div class="po-conn-stat-label">Connected Providers</div>
            <div class="po-conn-stat-val">{connected_count} / {available_count}</div>
        </div>
        <div class="po-conn-stat">
            <div class="po-conn-stat-label">Available Providers</div>
            <div class="po-conn-stat-val">{available_count}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if connected_count == 0:
    st.info(
        "**Connect your first AI provider** — Add your own API key below to start using AI models in PromptOpt."
    )

# Clean 2-column provider card grid
for row_start in range(0, len(PROVIDERS), 2):
    cols = st.columns(2, gap="large")
    for col, prov in zip(cols, PROVIDERS[row_start : row_start + 2]):
        pid = prov["id"]
        label = prov["label"]
        name = prov["name"]
        has_account = bool(is_signed_in and saved_account_detail.get(pid, {}).get("configured"))
        has_session = bool(session_keys.get(pid, "").strip())
        connected = has_account or has_session
        db_verified = bool(saved_account_detail.get(pid, {}).get("is_verified", False)) if has_account else False
        is_verified = db_verified or bool(verified_map.get(pid, False))
        err_msg = _get_provider_error(pid)
        configured_model = api_client.resolve_model_name(label)

        if err_msg:
            badge_cls, badge_text = "po-badge-error", "Connection Error"
        elif connected and is_verified:
            badge_cls, badge_text = "po-badge-verified", "Connection Verified"
        elif connected:
            badge_cls, badge_text = "po-badge-saved", "Key Saved / Not Verified"
        else:
            badge_cls, badge_text = "po-badge-off", "Not Connected"

        with col:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="po-prov-head">
                        <div class="po-prov-title-wrap">
                            <span class="po-prov-icon">{lucide_icon(prov['icon'], 18, '#142B4A')}</span>
                            <div class="po-prov-name">{name}</div>
                        </div>
                        <span class="po-conn-badge {badge_cls}">{badge_text}</span>
                    </div>
                    <div class="po-prov-desc">{prov['description']}</div>
                    """,
                    unsafe_allow_html=True,
                )

                if not connected:
                    with st.form(f"conn_form_{pid}", clear_on_submit=False, border=False):
                        key_val = st.text_input(
                            f"{name} API Key",
                            type="password",
                            placeholder=prov["placeholder"],
                            key=f"conn_input_{pid}",
                            label_visibility="collapsed",
                        )
                        submitted = st.form_submit_button(
                            "Connect Provider",
                            type="primary",
                            use_container_width=True,
                        )
                    if submitted:
                        cleaned = (key_val or "").strip()
                        if not cleaned:
                            error_map[pid] = "Please enter an API key before connecting."
                            st.rerun()
                        else:
                            with st.spinner(f"Validating {name} API key..."):
                                ok, msg = _test_provider_key(label, cleaned, provider_id=pid)
                            if ok:
                                if is_signed_in:
                                    try:
                                        api_client.save_user_api_key(pid, cleaned)
                                    except api_client.APIClientError as exc:
                                        error_map[pid] = f"Could not save key: {exc}"
                                        st.rerun()
                                session_keys[pid] = cleaned
                                verified_map[pid] = True
                                error_map.pop(pid, None)
                                st.success(f"{name} connected and verified.")
                                st.rerun()
                            else:
                                verified_map[pid] = False
                                error_map[pid] = msg
                                st.rerun()
                    if err_msg:
                        st.error(err_msg)
                else:
                    masked = (
                        saved_account_detail.get(pid, {}).get("masked_key")
                        if has_account
                        else _mask_local(session_keys.get(pid, ""))
                    )
                    storage_note = "Saved to account" if has_account else "Active in browser session"
                    st.markdown(
                        f"<div style='font-size:12.5px;color:#1D2939;background:#F3F6FA;"
                        f"border:1px solid #DCE3EC;border-radius:8px;padding:8px 10px;margin-bottom:10px;'>"
                        f"Saved key: <code>{masked or '••••••••'}</code>"
                        f"<span style='color:#667085;margin-left:8px;'>· {storage_note}</span></div>",
                        unsafe_allow_html=True,
                    )
                    if err_msg:
                        st.error(err_msg)

                    b1, b2, b3 = st.columns([1.1, 1.1, 1.0])
                    if b1.button("Test Connection", key=f"test_btn_{pid}", use_container_width=True):
                        with st.spinner(f"Testing {name}..."):
                            test_key = session_keys.get(pid, "").strip() or None
                            ok, msg = _test_provider_key(label, test_key, provider_id=pid)
                        if ok:
                            verified_map[pid] = True
                            error_map.pop(pid, None)
                            st.toast(f"{name}: Connection verified.")
                        else:
                            verified_map[pid] = False
                            error_map[pid] = msg
                        st.rerun()

                    if b2.button("Update API Key", key=f"upd_toggle_{pid}", use_container_width=True):
                        update_open[pid] = not update_open.get(pid, False)
                        confirm_disconnect[pid] = False
                        st.rerun()

                    if b3.button("Disconnect", key=f"disc_req_{pid}", use_container_width=True):
                        confirm_disconnect[pid] = True
                        update_open[pid] = False
                        st.rerun()

                    if update_open.get(pid, False):
                        new_key = st.text_input(
                            f"New {name} API Key",
                            type="password",
                            placeholder=prov["placeholder"],
                            key=f"upd_input_{pid}",
                        )
                        u1, u2 = st.columns(2)
                        if u1.button("Save Updated Key", key=f"upd_save_{pid}", type="primary", use_container_width=True):
                            cleaned = (new_key or "").strip()
                            if not cleaned:
                                error_map[pid] = "Enter a new API key before saving."
                                st.rerun()
                            with st.spinner(f"Validating new {name} key..."):
                                ok, msg = _test_provider_key(label, cleaned, provider_id=pid)
                            if ok:
                                if is_signed_in:
                                    try:
                                        api_client.save_user_api_key(pid, cleaned)
                                    except api_client.APIClientError as exc:
                                        error_map[pid] = f"Could not update key: {exc}"
                                        st.rerun()
                                session_keys[pid] = cleaned
                                verified_map[pid] = True
                                error_map.pop(pid, None)
                                update_open[pid] = False
                                st.rerun()
                            else:
                                error_map[pid] = msg
                                st.rerun()
                        if u2.button("Cancel", key=f"upd_cancel_{pid}", use_container_width=True):
                            update_open[pid] = False
                            st.rerun()

                    if confirm_disconnect.get(pid, False):
                        st.warning(f"Disconnect **{name}**? Future requests will no longer use this key.")
                        d1, d2 = st.columns(2)
                        if d1.button("Confirm Disconnect", key=f"disc_confirm_{pid}", type="primary", use_container_width=True):
                            if is_signed_in:
                                try:
                                    api_client.delete_user_api_key(pid)
                                except api_client.APIClientError as exc:
                                    error_map[pid] = f"Could not disconnect: {exc}"
                                    st.rerun()
                            session_keys[pid] = ""
                            verified_map.pop(pid, None)
                            error_map.pop(pid, None)
                            confirm_disconnect[pid] = False
                            st.rerun()
                        if d2.button("Cancel", key=f"disc_cancel_{pid}", use_container_width=True):
                            confirm_disconnect[pid] = False
                            st.rerun()

st.markdown(
    '<div class="po-conn-sec-note">'
    'Your API keys are used to connect to the selected AI providers. Keep your credentials private and never share them.'
    '</div>',
    unsafe_allow_html=True,
)
