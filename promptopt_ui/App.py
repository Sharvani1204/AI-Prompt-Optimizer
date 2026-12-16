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
        return "Unknown"
    return str(ts).replace("T", " ")[:16]


def _load_dashboard_history(limit: int) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    try:
        rows = api_client.get_history(limit=limit)
        return rows, None
    except api_client.APIClientError as exc:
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
        "token_savings": ("Not tracked", "Token usage is not persisted in SQLite"),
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
            <p>Analyze, optimize, and evaluate prompts across multiple LLMs using Bayesian Search and Gradient-Based Refinement.</p>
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
        render_stat_card("Total Optimization Runs", stats["runs"][0], stats["runs"][1], "workflow")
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
                f"{lucide_icon('wand-sparkles', 18, PALETTE['navy'])} **New Optimization**",
                unsafe_allow_html=True,
            )
            st.caption("Analyze weaknesses and run Bayesian + text refinement.")
            if st.button("New Optimization", key="qa_new_opt", type="primary", use_container_width=True):
                st.session_state["active_view"] = "New Optimization"
                st.rerun()
    with qa2:
        with st.container(border=True):
            st.markdown(
                f"{lucide_icon('git-compare-arrows', 18, PALETTE['navy'])} **Compare LLMs**",
                unsafe_allow_html=True,
            )
            st.caption("Benchmark GPT, Gemini, Claude, and Llama responses.")
            if st.button("Compare LLMs", key="qa_compare", use_container_width=True):
                st.session_state["active_view"] = "LLM Comparison"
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
            "Create your first prompt analysis or optimization run from the New Optimization module.",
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
                        st.session_state["active_view"] = "Optimization Runs"
                        st.rerun()
                else:
                    if st.button("View History", key=f"dash_view_hist_{prompt_id}_{idx}", use_container_width=True):
                        st.session_state["selected_history_id"] = prompt_id
                        st.session_state["active_view"] = "History"
                        st.rerun()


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

VIEW_DISPATCH.get(st.session_state.get("active_view", "Dashboard"), render_dashboard)()
