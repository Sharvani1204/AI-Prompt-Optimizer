import runpy
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import streamlit as st
from utils.ui import (
    PALETTE,
    PROMPTOPT_LOGO_DATA_URI,
    inject_ui,
    lucide_icon,
    promptopt_logo,
    render_empty_state,
    render_stat_card,
)
import api_client

st.set_page_config(
    page_title="PromptOpt Workbench",
    page_icon=PROMPTOPT_LOGO_DATA_URI,
    layout="wide",
    initial_sidebar_state="expanded",
)


def _sync_auth_cookie() -> None:
    """Persist or clear the auth cookie in the browser using Streamlit components."""
    import streamlit.components.v1 as components
    set_tok = st.session_state.pop("_set_auth_cookie", None)
    clear_tok = st.session_state.pop("_clear_auth_cookie", False)
    if set_tok:
        components.html(
            f'<script>document.cookie = "promptopt_token={set_tok}; path=/; max-age=86400; SameSite=Lax";</script>',
            height=0,
        )
    elif clear_tok:
        components.html(
            '<script>document.cookie = "promptopt_token=; path=/; max-age=0; SameSite=Lax";</script>',
            height=0,
        )


def _restore_auth_from_cookie() -> None:
    """Synchronously restore authenticated user from st.context.cookies BEFORE rendering sidebar."""
    if st.session_state.get("authenticated") and st.session_state.get("auth_token"):
        return
    if st.session_state.get("_auth_cookie_checked"):
        return
    st.session_state["_auth_cookie_checked"] = True
    try:
        cookie_token = st.context.cookies.get("promptopt_token")
    except Exception:
        cookie_token = None
    if not cookie_token:
        return
    try:
        user = api_client.get_current_user(cookie_token)
        if user:
            st.session_state["authenticated"] = True
            st.session_state["user"] = user
            st.session_state["auth_token"] = cookie_token
    except api_client.APIClientError:
        st.session_state["_clear_auth_cookie"] = True


_restore_auth_from_cookie()
_sync_auth_cookie()
inject_ui()


def _format_timestamp(ts: Optional[str]) -> str:
    if not ts:
        return "Unknown"
    return str(ts).replace("T", " ")[:16]


def _normalize_guest_session_runs(session_runs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Map Guest Mode session_runs dicts into the same shape as GET /history records."""
    normalized: List[Dict[str, Any]] = []
    for idx, run in enumerate(session_runs or []):
        if not isinstance(run, dict):
            continue
        pid = run.get("prompt_id") or (idx + 1)
        prompt_text = run.get("original_prompt") or run.get("prompt_name") or ""
        orig_score = run.get("original_score")
        opt_score = run.get("optimized_score")
        target_llm = run.get("target_llm") or "Unspecified"
        opt_entry: Dict[str, Any] = {
            "optimized_text": run.get("optimized_prompt", ""),
            "optimized_score": opt_score,
            "prompting_technique": run.get("prompting_technique", "Zero-Shot"),
        }
        normalized.append(
            {
                "id": pid,
                "prompt_text": prompt_text,
                "overall_score": orig_score,
                "optimizations": [opt_entry],
                "responses": [{"model_name": target_llm}] if target_llm else [],
                "created_at": run.get("created_at") or "Current session",
            }
        )
    return normalized


def _load_dashboard_history(limit: int) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    if not st.session_state.get("authenticated") or not st.session_state.get("auth_token"):
        guest_runs = st.session_state.get("session_runs") or []
        return _normalize_guest_session_runs(guest_runs[:limit]), None
    try:
        rows = api_client.get_history(limit=limit)
        return rows, None
    except api_client.APIClientError as exc:
        if exc.status_code == 401:
            st.session_state["authenticated"] = False
            st.session_state["user"] = None
            st.session_state["auth_token"] = None
            return [], "Session expired — please sign in again."
        return [], str(exc)


def _compute_stats(history: List[Dict[str, Any]], backend_error: Optional[str]) -> Dict[str, Tuple[str, str]]:
    if backend_error:
        return {
            "runs": ("Unavailable", "Backend API offline"),
            "avg_score": ("Unavailable", "Start FastAPI to load DB metrics"),
            "token_savings": ("Not tracked", "No live telemetry stored"),
            "budget": ("Not tracked", "No billing ledger configured"),
        }

    total_prompts = len(history)
    total_opt_runs = sum(len(item.get("optimizations", [])) for item in history)

    latest_scores: List[float] = []
    lifts: List[float] = []
    for item in history:
        base_score = item.get("overall_score")
        opts = item.get("optimizations", [])
        if opts:
            latest_opt = opts[-1]
            opt_score = latest_opt.get("optimized_score")
            if opt_score is not None:
                latest_scores.append(float(opt_score))
                if base_score is not None:
                    lifts.append(float(opt_score) - float(base_score))
                continue
        if base_score is not None:
            latest_scores.append(float(base_score))

    if total_opt_runs == 0 and total_prompts == 0:
        runs_val = "0"
        runs_sub = "No optimization runs recorded yet"
    else:
        runs_val = str(total_opt_runs)
        runs_sub = f"Across {total_prompts} analyzed prompt(s)"

    if latest_scores:
        avg_s = sum(latest_scores) / len(latest_scores)
        avg_val = f"{avg_s:.1f}%"
        if lifts:
            avg_lift = sum(lifts) / len(lifts)
            avg_sub = f"Avg optimization lift: {avg_lift:+.1f} pts"
        else:
            avg_sub = f"Based on {len(latest_scores)} scored prompt(s)"
    else:
        avg_val = "No data"
        avg_sub = "Run Analyze or Optimize to score prompts"

    max_iters = int(st.session_state.get("settings", {}).get("max_iterations", 10))
    return {
        "runs": (runs_val, runs_sub),
        "avg_score": (avg_val, avg_sub),
        "token_savings": ("Not tracked", "Live token telemetry not stored yet"),
        "budget": (f"{max_iters} iters / run", "API spend telemetry not tracked"),
    }


def render_dashboard() -> None:
    history_limit = int(st.session_state.get("settings", {}).get("history_limit", 50))
    history, backend_error = _load_dashboard_history(limit=history_limit)

    # A. Welcome Section
    st.markdown(
        """
        <div class="po-hero-banner">
            <div class="po-project-subtitle">AI Prompt Optimization &amp; Evaluation Workbench</div>
            <h1>PromptOpt Workbench</h1>
            <p>Analyze, optimize, and evaluate prompts across multiple LLMs using Hybrid Optimization (LLM Rewriting, Candidate Generation, Bayesian Search, and Gradient-Inspired Refinement).</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if backend_error:
        st.warning(f"Backend connection notice: {backend_error}")

    # B. Statistics Cards
    stats = _compute_stats(history, backend_error)
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        render_stat_card("Total Optimization Runs", stats["runs"][0], stats["runs"][1], "activity")
    with c2:
        render_stat_card("Average Prompt Quality Score", stats["avg_score"][0], stats["avg_score"][1], "bar-chart-3")
    with c3:
        render_stat_card("Estimated Token Savings", stats["token_savings"][0], stats["token_savings"][1], "zap")
    with c4:
        render_stat_card("Remaining Budget", stats["budget"][0], stats["budget"][1], "shield-check")

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # C. Quick Actions
    st.subheader("Quick Actions")
    qa1, qa2, qa3, qa4 = st.columns(4, gap="medium")
    with qa1:
        with st.container(border=True):
            st.markdown(
                f"{lucide_icon('wand-sparkles', 18, PALETTE['navy'])} **Optimize Prompt**",
                unsafe_allow_html=True,
            )
            st.caption("Analyze weaknesses and run Hybrid Optimization.")
            if st.button("Optimize Prompt", key="qa_new_opt", type="primary", use_container_width=True):
                st.session_state["active_view"] = "Optimization"
                st.rerun()
    with qa2:
        with st.container(border=True):
            st.markdown(
                f"{lucide_icon('git-compare-arrows', 18, PALETTE['navy'])} **Compare Models**",
                unsafe_allow_html=True,
            )
            st.caption("Benchmark GPT, Gemini, Claude, and Llama responses.")
            if st.button("Compare Models", key="qa_compare", use_container_width=True):
                st.session_state["active_view"] = "Compare Models"
                st.rerun()
    with qa3:
        with st.container(border=True):
            st.markdown(
                f"{lucide_icon('history', 18, PALETTE['navy'])} **View History**",
                unsafe_allow_html=True,
            )
            st.caption("Inspect stored prompt scores, runs, and feedback.")
            if st.button("View History", key="qa_history", use_container_width=True):
                st.session_state["active_view"] = "History"
                st.rerun()
    with qa4:
        with st.container(border=True):
            st.markdown(
                f"{lucide_icon('book-open', 18, PALETTE['navy'])} **Prompt Templates**",
                unsafe_allow_html=True,
            )
            st.caption("Browse curated starter prompts for coding, analysis, and writing.")
            if st.button("Prompt Templates", key="qa_templates", use_container_width=True):
                st.session_state["active_view"] = "Prompt Templates"
                st.rerun()

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # D & E. Recent Optimization Activity
    st.subheader("Recent Optimization Activity")
    if backend_error:
        render_empty_state(
            "Unable to load recent optimization activity",
            "Start the FastAPI backend (uvicorn api:app --port 8000) and refresh to view stored SQLite runs.",
            icon_name="server",
        )
        return

    if not history:
        render_empty_state(
            "No optimization activity yet",
            "Create your first prompt analysis or optimization run from the Optimization module.",
            icon_name="wand-sparkles",
        )
        return

    with st.container(border=True):
        header_cols = st.columns([3.2, 1.1, 1.4, 1.1, 1.4, 1.2])
        header_cols[0].markdown("**Prompt**")
        header_cols[1].markdown("**Target LLM**")
        header_cols[2].markdown("**Quality Score**")
        header_cols[3].markdown("**Status**")
        header_cols[4].markdown("**Date / Time**")
        header_cols[5].markdown("**Action**")
        st.divider()

        for idx, rec in enumerate(history[:8]):
            prompt_id = rec.get("id")
            raw_text = (rec.get("prompt_text") or "").strip().replace("\n", " ")
            short_prompt = (raw_text[:72] + "...") if len(raw_text) > 72 else (raw_text or "(Empty prompt)")

            opts = rec.get("optimizations", [])
            resps = rec.get("responses", [])

            if resps:
                target_llm = api_client.friendly_llm_name(resps[-1].get("model_name", ""))
            else:
                target_llm = "Unspecified"

            base_score = rec.get("overall_score")
            if opts:
                opt_score = opts[-1].get("optimized_score")
                score_str = f"{float(base_score):.1f} -> {float(opt_score):.1f}" if (base_score is not None and opt_score is not None) else "Available"
                status_label = "Evaluated" if resps else "Optimized"
                badge_cls = "po-pill-ok" if resps else "po-pill-accent"
            else:
                score_str = f"{float(base_score):.1f}%" if base_score is not None else "N/A"
                status_label = "Analyzed"
                badge_cls = "po-pill-warn"

            dt_str = _format_timestamp(rec.get("created_at"))

            row_cols = st.columns([3.2, 1.1, 1.4, 1.1, 1.4, 1.2])
            row_cols[0].markdown(f"`#{prompt_id}` {escape(short_prompt)}")
            row_cols[1].markdown(escape(target_llm))
            row_cols[2].markdown(f"`{score_str}`")
            row_cols[3].markdown(f'<span class="po-pill {badge_cls}">{status_label}</span>', unsafe_allow_html=True)
            row_cols[4].caption(dt_str)

            with row_cols[5]:
                if opts:
                    if st.button("View Run", key=f"dash_view_run_{prompt_id}_{idx}", use_container_width=True):
                        st.session_state["selected_run_id"] = prompt_id
                        st.session_state["active_view"] = "Optimization"
                        st.rerun()
                else:
                    if st.button("View History", key=f"dash_view_hist_{prompt_id}_{idx}", use_container_width=True):
                        st.session_state["selected_history_id"] = prompt_id
                        st.session_state["active_view"] = "History"
                        st.rerun()


def render_auth_page() -> None:
    _, mid_col, _ = st.columns([1, 1.4, 1])
    with mid_col:
        if st.button("← Back to Workbench", key="auth_back_btn"):
            st.session_state["active_view"] = "Dashboard"
            st.rerun()
        brand_logo = promptopt_logo(56)
        st.markdown(
            f"""
            <div style="text-align:center; margin-bottom:14px;">
                <div style="display:inline-flex; align-items:center; justify-content:center; margin-bottom:8px;">
                    {brand_logo}
                </div>
                <h1 style="font-size:24px; font-weight:700; color:#0F2744; margin:0 0 4px 0; text-align:center; width:100%;">PromptOpt Workbench</h1>
                <p style="font-size:13.5px; color:{PALETTE['text_secondary']}; margin:0;">
                    Sign in or create an account to analyze, optimize, and compare LLM prompts.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            tab_signin, tab_signup = st.tabs(["Sign In", "Create Account"])

            with tab_signin:
                with st.form("auth_signin_form", clear_on_submit=False, border=False):
                    login_email = st.text_input("Email", placeholder="you@example.com", key="auth_login_email")
                    login_pw = st.text_input("Password", type="password", placeholder="Enter your password", key="auth_login_pw")
                    signin_submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if signin_submitted:
                    if not login_email.strip() or not login_pw:
                        st.error("Please enter both email and password.")
                    else:
                        try:
                            res = api_client.login_user(login_email.strip(), login_pw)
                            tok = res.get("token")
                            st.session_state["authenticated"] = True
                            st.session_state["user"] = res.get("user")
                            st.session_state["auth_token"] = tok
                            st.session_state["_set_auth_cookie"] = tok
                            st.session_state["active_view"] = "Dashboard"
                            st.rerun()
                        except api_client.APIClientError as err:
                            st.error(str(err))

            with tab_signup:
                with st.form("auth_signup_form", clear_on_submit=False, border=False):
                    reg_name = st.text_input("Full Name", placeholder="Alex Rivera", key="auth_reg_name")
                    reg_email = st.text_input("Email", placeholder="you@example.com", key="auth_reg_email")
                    reg_pw = st.text_input("Password", type="password", placeholder="Minimum 6 characters", key="auth_reg_pw")
                    reg_pw2 = st.text_input("Confirm Password", type="password", placeholder="Re-enter password", key="auth_reg_pw2")
                    signup_submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)
                if signup_submitted:
                    if not reg_name.strip() or not reg_email.strip() or not reg_pw:
                        st.error("All fields are required.")
                    elif len(reg_pw) < 6:
                        st.error("Password must be at least 6 characters long.")
                    elif reg_pw != reg_pw2:
                        st.error("Passwords do not match.")
                    else:
                        try:
                            api_client.register_user(reg_name.strip(), reg_email.strip(), reg_pw)
                            login_res = api_client.login_user(reg_email.strip(), reg_pw)
                            tok = login_res.get("token")
                            st.session_state["authenticated"] = True
                            st.session_state["user"] = login_res.get("user")
                            st.session_state["auth_token"] = tok
                            st.session_state["_set_auth_cookie"] = tok
                            st.session_state["active_view"] = "Dashboard"
                            st.success("Account created! Signing you in...")
                            st.rerun()
                        except api_client.APIClientError as err:
                            st.error(str(err))


def render_profile() -> None:
    from datetime import datetime
    from utils.ui import render_header

    render_header("Profile", "Manage your account details and password.", icon_name="user")
    if not st.session_state.get("authenticated"):
        render_empty_state(
            "You're browsing as a guest",
            "Sign in or create an account to view your profile and manage account settings.",
            icon_name="user",
        )
        g1, g2, g3, g4 = st.columns([1.0, 1.2, 1.2, 1.0])
        with g2:
            if st.button("Sign In", key="guest_prof_signin", type="primary", use_container_width=True):
                st.session_state["auth_tab"] = "signin"
                st.session_state["active_view"] = "Auth"
                st.rerun()
        with g3:
            if st.button("Create Account", key="guest_prof_signup", use_container_width=True):
                st.session_state["auth_tab"] = "signup"
                st.session_state["active_view"] = "Auth"
                st.rerun()
        return

    user = st.session_state.get("user") or {}
    token = st.session_state.get("auth_token") or ""

    # Refresh profile from /auth/me if created_at is missing
    if token and not user.get("created_at"):
        try:
            fresh = api_client.get_current_user(token)
            if isinstance(fresh, dict):
                user = fresh
                st.session_state["user"] = fresh
        except api_client.APIClientError:
            pass

    full_name = str(user.get("full_name") or "User")
    email = str(user.get("email") or "")
    parts = [p[0].upper() for p in full_name.split() if p]
    initials = "".join(parts[:2]) or "U"

    created_raw = user.get("created_at")
    member_since = "Recently"
    if created_raw:
        try:
            dt = datetime.fromisoformat(str(created_raw).replace("Z", ""))
            member_since = dt.strftime("%B %d, %Y")
        except ValueError:
            member_since = str(created_raw)[:10]

    # 1. Profile Header Card
    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:16px; padding:4px 2px;">
                <div style="width:54px; height:54px; border-radius:50%; background-color:#0F2744; color:#FFFFFF;
                            display:flex; align-items:center; justify-content:center; font-size:19px; font-weight:700; flex-shrink:0;">
                    {escape(initials)}
                </div>
                <div>
                    <div style="font-size:18px; font-weight:700; color:#0F2744;">{escape(full_name)}</div>
                    <div style="font-size:13.5px; color:{PALETTE['text_secondary']};">{escape(email)}</div>
                    <div style="font-size:12.5px; color:{PALETTE['accent_blue']}; margin-top:2px;">Member since {escape(member_since)}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    c1, c2 = st.columns(2, gap="large")

    # 2. Account Details Form
    with c1:
        with st.container(border=True):
            st.markdown('<div class="po-card-title">Account Details</div>', unsafe_allow_html=True)
            with st.form("profile_details_form", clear_on_submit=False, border=False):
                new_name = st.text_input("Full Name", value=full_name)
                st.text_input("Email", value=email, disabled=True)
                save_clicked = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
            if save_clicked:
                if not new_name.strip():
                    st.error("Full name cannot be empty.")
                else:
                    try:
                        updated = api_client.update_profile(token, new_name.strip())
                        st.session_state["user"] = updated
                        st.success("Profile updated successfully.")
                        st.rerun()
                    except api_client.APIClientError as err:
                        st.error(str(err))

    # 3. Change Password Form
    with c2:
        with st.container(border=True):
            st.markdown('<div class="po-card-title">Change Password</div>', unsafe_allow_html=True)
            with st.form("profile_password_form", clear_on_submit=True, border=False):
                cur_pw = st.text_input("Current Password", type="password", placeholder="Enter current password")
                new_pw = st.text_input("New Password", type="password", placeholder="Minimum 6 characters")
                conf_pw = st.text_input("Confirm New Password", type="password", placeholder="Re-enter new password")
                pw_clicked = st.form_submit_button("Update Password", type="primary", use_container_width=True)
            if pw_clicked:
                if not cur_pw or not new_pw or not conf_pw:
                    st.error("All password fields are required.")
                elif len(new_pw) < 6:
                    st.error("New password must be at least 6 characters long.")
                elif new_pw != conf_pw:
                    st.error("New passwords do not match.")
                else:
                    try:
                        api_client.change_password(token, cur_pw, new_pw)
                        st.success("Password updated successfully.")
                    except api_client.APIClientError as err:
                        st.error(str(err))


def render_coming_soon() -> None:
    view_name = st.session_state.get("active_view", "Page")
    render_empty_state(
        f"{view_name} — Coming soon",
        "This module is not implemented yet.",
        icon_name="sparkles",
    )


BASE_DIR = Path(__file__).parent
VIEW_DISPATCH = {
    "Dashboard": render_dashboard,
    "Optimization": lambda: runpy.run_path(str(BASE_DIR / "pages" / "1_New_Optimization.py"), run_name="__main__"),
    "Compare Models": lambda: runpy.run_path(str(BASE_DIR / "pages" / "3_Compare.py"), run_name="__main__"),
    "Prompt Templates": lambda: runpy.run_path(str(BASE_DIR / "pages" / "6_Prompt_Templates.py"), run_name="__main__"),
    "History": lambda: runpy.run_path(str(BASE_DIR / "pages" / "4_History.py"), run_name="__main__"),
    "API Console": lambda: runpy.run_path(str(BASE_DIR / "pages" / "5_API_Console.py"), run_name="__main__"),
    "Settings": lambda: runpy.run_path(str(BASE_DIR / "pages" / "Settings.py"), run_name="__main__"),
    "Profile": render_profile,
    "Auth": render_auth_page,
}

VIEW_DISPATCH.get(st.session_state.get("active_view", "Dashboard"), render_coming_soon)()
