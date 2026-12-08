import json
import streamlit as st
from utils.ui import render_header, init_session_state

init_session_state()
render_header("User Profile", "Manage your personal identity, security, preferences, and usage quota.")

prof = st.session_state["profile"]

# 1. Core Identity Card
with st.container(border=True):
    st.markdown('<div class="po-card-title">Core Identity</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    name = c1.text_input("Display Name", value=prof["display_name"])
    email = c2.text_input("Email Address", value=prof["email"])
    c3, c4 = st.columns(2)
    role = c3.text_input("Role / Team", value=prof["role"])
    initials = c4.text_input("Avatar Initials", value=prof["initials"], max_chars=3)
    if st.button("Save Identity", type="primary"):
        prof.update({"display_name": name, "email": email, "role": role, "initials": initials.upper()})
        st.toast("Profile identity saved.")

# 2. Security & Active Sessions Card
with st.container(border=True):
    st.markdown('<div class="po-card-title">Security & Active Sessions</div>', unsafe_allow_html=True)
    s1, s2 = st.columns(2)
    with s1:
        st.text_input("New Password", type="password", placeholder="••••••••••••")
        prof["two_fa"] = st.toggle("Two-Factor Authentication (2FA)", value=prof["two_fa"])
    with s2:
        st.markdown("**Active Sessions**")
        st.markdown("- `Windows · Chrome` (Current session)")
        st.markdown("- `macOS ·VS Code` (Last active 2h ago)")
        if st.button("Sign out other devices"):
            st.toast("Signed out all other active sessions.")

# 3. Personal Preferences Card
with st.container(border=True):
    st.markdown('<div class="po-card-title">Personal Preferences</div>', unsafe_allow_html=True)
    p1, p2, p3 = st.columns(3)
    prof["ui_theme"] = p1.selectbox("UI Theme", ["Light", "Dark", "System"], index=["Light", "Dark", "System"].index(prof["ui_theme"]))
    cats = ["General", "Code Generation", "Summarization", "Data Extraction", "Reasoning"]
    prof["default_category"] = p2.selectbox("Default Task Category", cats, index=cats.index(prof["default_category"]))
    prof["timezone"] = p3.selectbox("Timezone", ["UTC", "America/New_York", "Europe/London", "Asia/Kolkata"], index=0)
    n1, n2 = st.columns(2)
    prof["notify_complete"] = n1.checkbox("Notify on optimization completion", value=prof["notify_complete"])
    prof["notify_budget"] = n2.checkbox("Notify on budget threshold warning", value=prof["notify_budget"])

# 4. Usage & Quota Snapshot
with st.container(border=True):
    st.markdown('<div class="po-card-title">Usage & Quota Snapshot</div>', unsafe_allow_html=True)
    u1, u2, u3 = st.columns(3)
    u1.metric("Personal Token Usage", "142,800", "+12% vs last mo")
    u2.metric("Optimization Runs Executed", "38", "31 improved")
    u3.metric("Remaining Quota / Credits", "$18.40", "of $25.00 cap")

# 5. Danger Zone Card
st.markdown('<div class="po-card-danger"><div class="po-card-title" style="color:#DC2626;">Danger Zone</div>', unsafe_allow_html=True)
d1, d2 = st.columns(2)
with d1:
    export_data = json.dumps({"profile": prof, "history": st.session_state.get("history_rows", [])}, indent=2)
    st.download_button("Export Prompt History (JSON)", data=export_data, file_name="promptopt_export.json", mime="application/json")
with d2:
    confirm_del = st.checkbox("Confirm account deactivation")
    if st.button("Deactivate Account", disabled=not confirm_del):
        st.error("Account deactivation requested (demo mode).")
st.markdown("</div>", unsafe_allow_html=True)
