import streamlit as st
from utils.ui import DEFAULT_SETTINGS, init_session_state, render_header
import api_client

init_session_state()

render_header(
    "Settings",
    "Customize your PromptOpt experience and manage your default optimization preferences.",
    icon_name="settings",
)

saved = dict(st.session_state.get("settings") or DEFAULT_SETTINGS)
is_signed_in = bool(st.session_state.get("authenticated") and st.session_state.get("auth_token"))
user = st.session_state.get("user") or {}

# Check real provider connection status (never treat unconfigured providers as connected)
saved_account_keys = {"openai": False, "gemini": False, "anthropic": False, "groq": False}
if is_signed_in:
    try:
        saved_account_keys = api_client.get_saved_api_keys()
    except api_client.APIClientError:
        pass
session_keys = st.session_state.get("session_api_keys") or {}

provider_id_map = api_client.PROVIDER_KEY_MAP
connected_llms = [
    llm
    for llm in api_client.LLM_OPTIONS
    if saved_account_keys.get(provider_id_map.get(llm, ""), False)
    or bool(session_keys.get(provider_id_map.get(llm, ""), "").strip())
]

# Top action bar (Save / Reset)
act_l, act_m, act_r = st.columns([2.4, 1.0, 1.0])
if act_r.button("Reset to Defaults", use_container_width=True):
    st.session_state["settings_confirm_reset"] = True

if st.session_state.get("settings_confirm_reset"):
    st.warning("Reset all preferences to application defaults? Your API keys and history will not be affected.")
    rc1, rc2, _ = st.columns([1.0, 0.8, 2.2])
    if rc1.button("Confirm Reset", type="primary", use_container_width=True):
        st.session_state["settings"] = dict(DEFAULT_SETTINGS)
        st.session_state["target_llm"] = DEFAULT_SETTINGS["default_llm"]
        st.session_state["task_category"] = DEFAULT_SETTINGS["default_category"]
        st.session_state["quality_threshold"] = DEFAULT_SETTINGS["quality_threshold"]
        st.session_state["max_iterations"] = DEFAULT_SETTINGS["max_iterations"]
        st.session_state.pop("settings_confirm_reset", None)
        st.success("Preferences reset to defaults.")
        st.rerun()
    if rc2.button("Cancel", key="settings_reset_cancel", use_container_width=True):
        st.session_state.pop("settings_confirm_reset", None)
        st.rerun()

# 1. Model & Optimization Preferences
with st.container(border=True):
    st.markdown('<div class="po-card-title">Model &amp; Optimization Preferences</div>', unsafe_allow_html=True)
    if not connected_llms:
        st.info("No connected AI provider available. Please connect a provider through the API Console.")
        if st.button("Open API Console", key="settings_open_console_empty"):
            st.session_state["active_view"] = "API Console"
            st.rerun()
        chosen_llm = saved.get("default_llm", "Gemini")
    else:
        cur_llm = saved.get("default_llm", connected_llms[0])
        if cur_llm not in connected_llms:
            cur_llm = connected_llms[0]
        m1, m2 = st.columns(2, gap="medium")
        chosen_llm = m1.selectbox(
            "Default AI Provider",
            options=connected_llms,
            index=connected_llms.index(cur_llm),
            help="Shows providers currently connected with a saved or session API key.",
        )
        configured_model = api_client.resolve_model_name(chosen_llm)
        m2.selectbox(
            "Default Model",
            options=[configured_model],
            index=0,
            help="Configured model for the selected provider.",
        )

    disconnected = [llm for llm in api_client.LLM_OPTIONS if llm not in connected_llms]
    if disconnected:
        st.caption(f"Disconnected providers: {', '.join(disconnected)}. Connect them in **API Console**.")

# 2. Optimization Parameters
with st.container(border=True):
    st.markdown('<div class="po-card-title">Optimization Parameters</div>', unsafe_allow_html=True)
    categories = ["General", "Coding", "Education", "Summarization", "Data Analysis", "Creative Writing"]
    cur_cat = saved.get("default_category", "General")
    if cur_cat not in categories:
        cur_cat = "General"

    p1, p2 = st.columns(2, gap="medium")
    chosen_cat = p1.selectbox("Default Task Category", options=categories, index=categories.index(cur_cat))
    chosen_iters = int(
        p2.number_input(
            "Optimization Iterations",
            min_value=2,
            max_value=20,
            value=int(saved.get("max_iterations", 10)),
            help="Maximum number of refinement cycles passed to POST /optimize.",
        )
    )

    p3, p4 = st.columns(2, gap="medium")
    chosen_threshold = float(
        p3.slider(
            "Optimization Threshold",
            min_value=70,
            max_value=100,
            value=max(70, int(saved.get("quality_threshold", 70))),
            format="%d%%",
            help="Target quality score threshold (minimum 70%).",
        )
    )
    chosen_auto_analyze = p4.toggle(
        "Auto-analyze prompt before optimization",
        value=bool(saved.get("auto_analyze", True)),
        help="Analyze the input prompt to identify weaknesses before starting optimization.",
    )

# 3. Application Preferences
with st.container(border=True):
    st.markdown('<div class="po-card-title">Application Preferences</div>', unsafe_allow_html=True)
    a1, a2 = st.columns(2, gap="medium")
    landing_opts = ["Dashboard", "Optimization"]
    cur_landing = saved.get("default_landing", "Dashboard")
    if cur_landing not in landing_opts:
        cur_landing = "Dashboard"
    chosen_landing = a1.selectbox("Default Landing Page", options=landing_opts, index=landing_opts.index(cur_landing))
    chosen_hist_limit = int(
        a2.number_input(
            "History Fetch Limit",
            min_value=10,
            max_value=200,
            value=int(saved.get("history_limit", 50)),
        )
    )

    a3, a4 = st.columns(2, gap="medium")
    chosen_notifs = a3.toggle("Application Notifications", value=bool(saved.get("notifications", True)))
    chosen_confirm_del = a4.toggle("Confirm Before Deletion", value=bool(saved.get("confirm_delete", True)))

# Unsaved changes detection & Save Changes button
new_settings = {
    **saved,
    "default_llm": chosen_llm,
    "default_category": chosen_cat,
    "quality_threshold": chosen_threshold,
    "max_iterations": chosen_iters,
    "auto_analyze": chosen_auto_analyze,
    "default_landing": chosen_landing,
    "history_limit": chosen_hist_limit,
    "notifications": chosen_notifs,
    "confirm_delete": chosen_confirm_del,
}
has_unsaved = any(new_settings.get(k) != saved.get(k) for k in new_settings)
if has_unsaved:
    act_l.caption("You have unsaved changes.")
if act_m.button("Save Changes", type="primary", use_container_width=True, disabled=not has_unsaved):
    st.session_state["settings"] = new_settings
    st.session_state["target_llm"] = chosen_llm
    st.session_state["task_category"] = chosen_cat
    st.session_state["quality_threshold"] = chosen_threshold
    st.session_state["max_iterations"] = chosen_iters
    st.success("Settings saved successfully.")
    st.rerun()

# 4. Privacy & Data Management
with st.container(border=True):
    st.markdown('<div class="po-card-title">Privacy &amp; Data Management</div>', unsafe_allow_html=True)
    st.markdown("Your AI provider credentials are managed securely through the **API Console**.")
    d1, d2, _ = st.columns([1.0, 1.0, 2.0])
    if d1.button("Manage History", use_container_width=True):
        st.session_state["active_view"] = "History"
        st.rerun()
    if d2.button("Open API Console", key="settings_open_console_priv", use_container_width=True):
        st.session_state["active_view"] = "API Console"
        st.rerun()

# 5. Account Preferences
with st.container(border=True):
    st.markdown('<div class="po-card-title">Account Preferences</div>', unsafe_allow_html=True)
    if is_signed_in:
        st.markdown(f"**Account Name:** {user.get('full_name', 'User')}")
        st.markdown(f"**Email Address:** {user.get('email', 'N/A')}")
        if st.button("Manage Profile", use_container_width=False):
            st.session_state["active_view"] = "Profile"
            st.rerun()
    else:
        st.caption("You are currently browsing in Guest Mode. Sign in to manage your account preferences.")
        if st.button("Sign In / Create Account", type="primary"):
            st.session_state["active_view"] = "Auth"
            st.rerun()
