import runpy
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import streamlit as st
from utils.ui import (
    PALETTE,
    inject_ui,
    lucide_icon,
    render_empty_state,
    render_stat_card,
)
import api_client

st.set_page_config(
    page_title="PromptOpt Workbench",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_ui()


def _format_timestamp(ts: Optional[str]) -> str:
    if not ts:
        return "—"
    return str(ts).replace("T", " ")[:16]


def _load_dashboard_history(limit: int) -> Tuple[List[Dict[str, Any]], bool]:
    try:
        rows = api_client.get_history(limit=limit)
        return rows, True
    except api_client.APIClientError:
        return [], False


def _compute_stats(history: List[Dict[str, Any]], backend_online: bool) -> Dict[str, Tuple[str, str]]:
    if not backend_online:
        runs_val = "—"
        runs_sub = "Connect backend to load run count"
    else:
        total_opt_runs = sum(len(item.get("optimizations", [])) for item in history)
        runs_val = str(total_opt_runs)
        runs_sub = (
            f"Across {len(history)} analyzed prompt(s)"
            if history
            else "No optimization runs recorded yet"
        )

    return {
        "runs": (runs_val, runs_sub),
        "avg_score": ("Not tracked yet", "Available once scoring aggregation is enabled"),
        "token_savings": ("Not tracked yet", "Available once token telemetry is stored"),
        "budget": ("Not tracked yet", "Available once usage billing is enabled"),
    }


def render_dashboard() -> None:
    base_url = api_client.get_base_url()
    history_limit = int(st.session_state.get("settings", {}).get("history_limit", 50))
    history, backend_online = _load_dashboard_history(limit=history_limit)

    # A. Welcome Section
    st.markdown(
        """
        <div class="po-hero-banner">
            <div class="po-project-subtitle">AI PROMPT OPTIMIZATION &amp; EVALUATION WORKBENCH</div>
            <h1>PromptOpt Workbench</h1>
            <p>Analyze, optimize, and evaluate prompts across multiple LLMs.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not backend_online:
        warn_col, retry_col = st.columns([4.2, 0.8], vertical_alignment="center")
        with warn_col:
            st.warning(f"Backend not reachable at {base_url}. Start it with: uvicorn api:app --port 8000")
        with retry_col:
            if st.button("Retry", key="dash_retry_backend", use_container_width=True):
                api_client.is_backend_online.clear()
                st.rerun()

    # B. Statistics Cards
    stats = _compute_stats(history, backend_online)
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        render_stat_card("Total Optimization Runs", stats["runs"][0], stats["runs"][1], "workflow")
    with c2:
        render_stat_card("Average Prompt Quality Score", stats["avg_score"][0], stats["avg_score"][1], "chart-no-axes-combined")
    with c3:
        render_stat_card("Estimated Token Savings", stats["token_savings"][0], stats["token_savings"][1], "zap")
    with c4:
        render_stat_card("Remaining Budget", stats["budget"][0], stats["budget"][1], "wallet")

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # C. Quick Actions
    st.subheader("Quick Actions")
    qa1, qa2, qa3, qa4 = st.columns(4, gap="medium")
    with qa1:
        with st.container(border=True):
            st.markdown(f"{lucide_icon('wand-sparkles', 18, PALETTE['navy'])} **New Optimization**", unsafe_allow_html=True)
            st.caption("Analyze and optimize a prompt.")
            if st.button("New Optimization", key="qa_new_opt", type="primary", use_container_width=True):
                st.session_state["active_view"] = "New Optimization"
                st.rerun()
    with qa2:
        with st.container(border=True):
            st.markdown(f"{lucide_icon('git-compare-arrows', 18, PALETTE['navy'])} **Compare LLMs**", unsafe_allow_html=True)
            st.caption("Benchmark outputs across LLMs.")
            if st.button("Compare LLMs", key="qa_compare", use_container_width=True):
                st.session_state["active_view"] = "LLM Comparison"
                st.rerun()
    with qa3:
        with st.container(border=True):
            st.markdown(f"{lucide_icon('history', 18, PALETTE['navy'])} **View History**", unsafe_allow_html=True)
            st.caption("Browse past runs and scores.")
            if st.button("View History", key="qa_history", use_container_width=True):
                st.session_state["active_view"] = "History"
                st.rerun()
    with qa4:
        with st.container(border=True):
            st.markdown(f"{lucide_icon('terminal-square', 18, PALETTE['navy'])} **Open API Console**", unsafe_allow_html=True)
            st.caption("Inspect API endpoints and JSON.")
            if st.button("Open API Console", key="qa_api", use_container_width=True):
                st.session_state["active_view"] = "API Console"
                st.rerun()

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # D. Recent Optimization Activity (Latest 5 runs)
    st.subheader("Recent Optimization Activity")
    if not backend_online or not history:
        render_empty_state(
            "No runs yet. Click New Optimization to start",
            "Your latest optimization runs will appear here once the backend is running and you submit a prompt.",
            icon_name="wand-sparkles",
        )
        return

    with st.container(border=True):
        header_cols = st.columns([1.4, 3.3, 1.2, 1.1, 1.1])
        header_cols[0].markdown("**Time**")
        header_cols[1].markdown("**Prompt Preview**")
        header_cols[2].markdown("**Target LLM**")
        header_cols[3].markdown("**Status**")
        header_cols[4].markdown("**Action**")
        st.divider()

        for idx, rec in enumerate(history[:5]):
            prompt_id = rec.get("id")
            raw_text = (rec.get("prompt_text") or "").strip().replace("\n", " ")
            prompt_preview = (raw_text[:60] + "...") if len(raw_text) > 60 else (raw_text or "(Empty prompt)")

            opts = rec.get("optimizations", [])
            resps = rec.get("responses", [])
            target_llm = api_client.friendly_llm_name(resps[-1].get("model_name", "")) if resps else "Unspecified"
            status_label = "Evaluated" if resps else ("Optimized" if opts else "Analyzed")
            badge_cls = "po-pill-ok" if resps else ("po-pill-accent" if opts else "po-pill-warn")
            dt_str = _format_timestamp(rec.get("created_at"))

            row_cols = st.columns([1.4, 3.3, 1.2, 1.1, 1.1])
            row_cols[0].caption(dt_str)
            row_cols[1].markdown(escape(prompt_preview))
            row_cols[2].markdown(escape(target_llm))
            row_cols[3].markdown(f'<span class="po-pill {badge_cls}">{status_label}</span>', unsafe_allow_html=True)
            with row_cols[4]:
                if opts:
                    if st.button("View Run", key=f"dash_view_run_{prompt_id}_{idx}", use_container_width=True):
                        st.session_state["selected_run_id"] = prompt_id
                        st.session_state["active_view"] = "Optimization Runs"
                        st.rerun()
                else:
                    if st.button("View History", key=f"dash_view_hist_{prompt_id}_{idx}", use_container_width=True):
                        st.session_state["selected_history_id"] = prompt_id
                        st.session_state["active_view"] = "History"
                        st.rerun()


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
    "New Optimization": lambda: runpy.run_path(str(BASE_DIR / "pages" / "1_New_Optimization.py"), run_name="__main__"),
    "Optimization Runs": lambda: runpy.run_path(str(BASE_DIR / "pages" / "2_Optimization_Run.py"), run_name="__main__"),
    "LLM Comparison": lambda: runpy.run_path(str(BASE_DIR / "pages" / "3_Compare.py"), run_name="__main__"),
    "Prompt Templates": lambda: runpy.run_path(str(BASE_DIR / "pages" / "6_Prompt_Templates.py"), run_name="__main__"),
    "History": lambda: runpy.run_path(str(BASE_DIR / "pages" / "4_History.py"), run_name="__main__"),
    "API Console": lambda: runpy.run_path(str(BASE_DIR / "pages" / "5_API_Console.py"), run_name="__main__"),
    "Settings": lambda: runpy.run_path(str(BASE_DIR / "pages" / "Settings.py"), run_name="__main__"),
}

VIEW_DISPATCH.get(st.session_state.get("active_view", "Dashboard"), render_coming_soon)()
