from datetime import date, datetime
from math import ceil
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st
from utils.ui import init_session_state, render_empty_state, render_header
from components import METRIC_LABELS, render_metric_bar, render_weaknesses_list
import api_client

init_session_state()

hdr_l, hdr_r = st.columns([3.6, 1.0])
with hdr_l:
    render_header(
        "History",
        "View, search and manage your previous prompt analyses, optimizations and AI model evaluations.",
        icon_name="history",
    )
with hdr_r:
    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
    refresh_clicked = st.button("Refresh History", type="primary", use_container_width=True)

if not st.session_state.get("authenticated"):
    render_empty_state(
        "Sign in to view your optimization history",
        "You're currently browsing in Guest Mode. Sign in or create an account to save and manage your personal history.",
        icon_name="history",
    )
    _, h2, h3, _ = st.columns([1.0, 1.2, 1.2, 1.0])
    with h2:
        if st.button("Sign In", key="hist_guest_signin", type="primary", use_container_width=True):
            st.session_state["active_view"] = "Auth"
            st.rerun()
    with h3:
        if st.button("Create Account", key="hist_guest_signup", use_container_width=True):
            st.session_state["active_view"] = "Auth"
            st.rerun()
    st.stop()


def _parse_date(iso_str: Optional[str]) -> Optional[date]:
    if not iso_str:
        return None
    try:
        return datetime.fromisoformat(str(iso_str).replace("Z", "")).date()
    except ValueError:
        try:
            return datetime.strptime(str(iso_str)[:10], "%Y-%m-%d").date()
        except ValueError:
            return None


def _derive_provider(rec: Dict[str, Any]) -> str:
    resps = rec.get("responses") or []
    if not resps:
        return "Unspecified"
    low = str(resps[-1].get("model_name", "")).lower()
    if "gpt" in low or "openai" in low:
        return "OpenAI"
    if "gemini" in low:
        return "Gemini"
    if "claude" in low or "anthropic" in low:
        return "Anthropic"
    if "llama" in low or "groq" in low:
        return "Llama"
    return "Unspecified"


def _derive_model_label(rec: Dict[str, Any]) -> str:
    resps = rec.get("responses") or []
    if resps:
        model = str(resps[-1].get("model_name", "") or "").strip()
        prov = _derive_provider(rec)
        return f"{prov} · {model}" if model else prov
    return "N/A"


def _derive_activity_type(rec: Dict[str, Any]) -> str:
    if rec.get("responses"):
        return "Evaluation"
    if rec.get("optimizations"):
        return "Optimization"
    return "Analysis"


def _derive_status(rec: Dict[str, Any]) -> str:
    if rec.get("responses"):
        return "Evaluated"
    if rec.get("optimizations"):
        return "Completed"
    return "Analyzed"


def _score_improvement(rec: Dict[str, Any]) -> Optional[float]:
    opts = rec.get("optimizations") or []
    if not opts or opts[-1].get("optimized_score") is None or rec.get("overall_score") is None:
        return None
    return float(opts[-1]["optimized_score"]) - float(rec["overall_score"])


def _display_score(rec: Dict[str, Any]) -> str:
    act = _derive_activity_type(rec)
    base = rec.get("overall_score")
    opts = rec.get("optimizations") or []
    resps = rec.get("responses") or []
    if act == "Evaluation" and resps and resps[-1].get("overall_score") is not None:
        return f"{float(resps[-1]['overall_score']):.1f}%"
    if act == "Optimization" and opts and opts[-1].get("optimized_score") is not None and base is not None:
        return f"{float(base):.1f}% → {float(opts[-1]['optimized_score']):.1f}%"
    return f"{float(base):.1f}%" if base is not None else "N/A"


if refresh_clicked:
    st.session_state.pop("history_rows", None)
    st.session_state.pop("hist_confirm_bulk_del", None)
    st.session_state.pop("hist_confirm_single_del", None)

limit = int(st.session_state.get("settings", {}).get("history_limit", 100))
with st.spinner("Loading history..."):
    try:
        rows: List[Dict[str, Any]] = api_client.get_history(limit=limit)
        st.session_state["history_rows"] = rows
    except api_client.APIClientError:
        st.error("Unable to load your history right now. Please try refreshing in a moment.")
        rows = st.session_state.get("history_rows", [])

if not rows:
    render_empty_state(
        "No activity yet",
        "Your prompt analyses, optimizations and evaluations will appear here.",
        icon_name="history",
    )
    if st.button("Start New Optimization", type="primary"):
        st.session_state["active_view"] = "Optimization"
        st.rerun()
    st.stop()

# 4 Summary Metrics computed strictly from actual authenticated-user records
total_records = len(rows)
successful_opts = sum(
    1 for r in rows if (r.get("optimizations") or []) and r["optimizations"][-1].get("optimized_score") is not None
)
all_lifts = [l for l in (_score_improvement(r) for r in rows) if l is not None]
all_ratings = [float(f["rating"]) for r in rows for f in (r.get("feedbacks") or []) if f.get("rating") is not None]

mc1, mc2, mc3, mc4 = st.columns(4)
mc1.metric("Total Records", str(total_records))
mc2.metric("Successful Optimizations", str(successful_opts))
mc3.metric("Average Score Improvement", f"{sum(all_lifts) / len(all_lifts):+.1f}%" if all_lifts else "N/A")
mc4.metric("Average User Rating", f"{sum(all_ratings) / len(all_ratings):.1f} / 5" if all_ratings else "N/A")

# Unified Search & Filter Section
with st.container(border=True):
    f1, f2, f3, f4 = st.columns([2.0, 1.1, 1.1, 1.1])
    search_query = f1.text_input(
        "Search",
        placeholder="Search original or optimized prompt text...",
        key="hist_search",
    )
    selected_activity = f2.selectbox(
        "Activity Type",
        options=["All Activities", "Analysis", "Optimization", "Evaluation"],
        key="hist_activity_filter",
    )
    provider_options = ["All Providers"] + sorted({_derive_provider(r) for r in rows})
    selected_provider = f3.selectbox(
        "Provider",
        options=provider_options,
        key="hist_provider_filter",
    )
    status_options = ["All Statuses"] + sorted({_derive_status(r) for r in rows})
    selected_status = f4.selectbox(
        "Status",
        options=status_options,
        key="hist_status_filter",
    )

    parsed_dates = [d for d in (_parse_date(r.get("created_at")) for r in rows) if d is not None]
    min_d = min(parsed_dates) if parsed_dates else date.today()
    max_d = max(parsed_dates) if parsed_dates else date.today()

    s1, s2, s3, s4 = st.columns([1.4, 1.2, 0.8, 0.8])
    date_range = s1.date_input("Date Range", value=(min_d, max_d), key="hist_date_range")
    sort_by = s2.selectbox(
        "Sort By",
        options=["Newest first", "Oldest first", "Highest score improvement", "Lowest score improvement"],
        key="hist_sort",
    )
    page_size = s3.selectbox("Per Page", options=[10, 20, 50], index=0, key="hist_page_size")
    s4.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
    if s4.button("Clear Filters", use_container_width=True):
        for k in ("hist_search", "hist_activity_filter", "hist_provider_filter", "hist_status_filter", "hist_date_range", "hist_sort"):
            st.session_state.pop(k, None)
        st.rerun()

# Apply filters
filtered: List[Dict[str, Any]] = []
for r in rows:
    if selected_activity != "All Activities" and _derive_activity_type(r) != selected_activity:
        continue
    if selected_provider != "All Providers" and _derive_provider(r) != selected_provider:
        continue
    if selected_status != "All Statuses" and _derive_status(r) != selected_status:
        continue

    rec_date = _parse_date(r.get("created_at"))
    if isinstance(date_range, tuple) and len(date_range) == 2 and rec_date is not None:
        if not (date_range[0] <= rec_date <= date_range[1]):
            continue
    elif isinstance(date_range, date) and rec_date is not None:
        if rec_date != date_range:
            continue

    if search_query.strip():
        q = search_query.lower()
        orig_txt = str(r.get("prompt_text", "")).lower()
        opt_txts = " ".join(str(o.get("optimized_text", "")).lower() for o in (r.get("optimizations") or []))
        if q not in orig_txt and q not in opt_txts:
            continue

    filtered.append(r)

# Sorting
if sort_by == "Oldest first":
    filtered.sort(key=lambda r: str(r.get("created_at", "")))
elif sort_by == "Highest score improvement":
    filtered.sort(key=lambda r: (_score_improvement(r) is not None, _score_improvement(r) or -9999.0), reverse=True)
elif sort_by == "Lowest score improvement":
    filtered.sort(key=lambda r: (_score_improvement(r) is None, _score_improvement(r) if _score_improvement(r) is not None else 9999.0))
else:
    filtered.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)

if not filtered:
    render_empty_state(
        "No records match your filters.",
        "Try adjusting your search text, activity type, provider, status, or date range.",
        icon_name="history",
    )
    if st.button("Clear Filters", key="hist_empty_clear"):
        for k in ("hist_search", "hist_activity_filter", "hist_provider_filter", "hist_status_filter", "hist_date_range", "hist_sort"):
            st.session_state.pop(k, None)
        st.rerun()
    st.stop()

# Pagination
total_pages = max(1, ceil(len(filtered) / page_size))
pg_c1, pg_c2 = st.columns([3.0, 1.0])
pg_c1.caption(f"Showing {len(filtered)} matching record(s) across {total_pages} page(s).")
current_page = int(pg_c2.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="hist_page"))
start_idx = (current_page - 1) * page_size
page_rows = filtered[start_idx : start_idx + page_size]

# Unified History Table
table_data = []
for r in page_rows:
    orig_txt = str(r.get("prompt_text", "")).replace("\n", " ").strip()
    table_data.append(
        {
            "Activity Type": _derive_activity_type(r),
            "Prompt Preview": (orig_txt[:72] + "...") if len(orig_txt) > 72 else orig_txt,
            "AI Provider / Model": _derive_model_label(r),
            "Score": _display_score(r),
            "Date / Time": str(r.get("created_at", ""))[:16].replace("T", " "),
            "Status": _derive_status(r),
        }
    )

event = st.dataframe(
    pd.DataFrame(table_data),
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="multi-row",
    key=f"hist_table_p{current_page}",
)
selected_indices = event.selection.rows if event and hasattr(event, "selection") else []
selected_ids = [int(page_rows[i]["id"]) for i in selected_indices if page_rows[i].get("id") is not None]

# Bulk Deletion Bar
if selected_ids:
    bd1, bd2 = st.columns([3.0, 1.2])
    bd1.info(f"**{len(selected_ids)}** record(s) selected on this page.")
    if bd2.button(f"Delete Selected ({len(selected_ids)})", use_container_width=True):
        st.session_state["hist_confirm_bulk_del"] = selected_ids

if st.session_state.get("hist_confirm_bulk_del"):
    ids_to_del = st.session_state["hist_confirm_bulk_del"]
    st.warning(f"Are you sure you want to permanently delete **{len(ids_to_del)}** selected record(s)? This cannot be undone.")
    cb1, cb2, _ = st.columns([1.0, 0.8, 2.2])
    if cb1.button("Confirm Bulk Delete", type="primary", use_container_width=True):
        try:
            deleted = api_client.delete_history_records(ids_to_del)
            st.session_state.pop("hist_confirm_bulk_del", None)
            st.session_state.pop("history_rows", None)
            st.toast(f"Deleted {deleted} record(s).")
            st.rerun()
        except api_client.APIClientError as err:
            st.error(str(err))
    if cb2.button("Cancel", key="hist_bulk_cancel", use_container_width=True):
        st.session_state.pop("hist_confirm_bulk_del", None)
        st.rerun()

# Record Details View
st.divider()
record_labels = [
    f"{_derive_activity_type(r)} · {str(r.get('prompt_text', ''))[:55].replace(chr(10), ' ')} ({str(r.get('created_at', ''))[:10]})"
    for r in page_rows
]
default_idx = selected_indices[0] if selected_indices else 0
chosen_label = st.selectbox("View Details", options=record_labels, index=default_idx, key=f"hist_det_sel_p{current_page}")
sel_rec = page_rows[record_labels.index(chosen_label)]
sel_id = int(sel_rec["id"])

opts = sel_rec.get("optimizations") or []
resps = sel_rec.get("responses") or []
fbs = sel_rec.get("feedbacks") or []

st.subheader(f"Record Details — {_derive_activity_type(sel_rec)} ({_derive_status(sel_rec)})")

a1, a2, a3, a4 = st.columns([1.2, 1.2, 1.2, 1.0])
if a1.button("Reuse Original Prompt", type="primary", use_container_width=True):
    st.session_state["prompt"] = sel_rec.get("prompt_text", "")
    st.session_state["analysis"] = None
    st.session_state["optimization"] = None
    st.session_state["active_view"] = "Optimization"
    st.rerun()
if opts and a2.button("Reuse Optimized Prompt", use_container_width=True):
    st.session_state["prompt"] = opts[-1].get("optimized_text", "")
    st.session_state["analysis"] = None
    st.session_state["optimization"] = None
    st.session_state["active_view"] = "Optimization"
    st.rerun()
if a4.button("Delete Record", use_container_width=True):
    st.session_state["hist_confirm_single_del"] = sel_id

if st.session_state.get("hist_confirm_single_del") == sel_id:
    st.warning("Permanently delete this record? This action cannot be undone.")
    sd1, sd2, _ = st.columns([1.0, 0.8, 2.2])
    if sd1.button("Confirm Delete", type="primary", use_container_width=True, key="hist_single_del_ok"):
        try:
            api_client.delete_history_records([sel_id])
            st.session_state.pop("hist_confirm_single_del", None)
            st.session_state.pop("history_rows", None)
            st.toast("Record deleted.")
            st.rerun()
        except api_client.APIClientError as err:
            st.error(str(err))
    if sd2.button("Cancel", key="hist_single_del_cancel", use_container_width=True):
        st.session_state.pop("hist_confirm_single_del", None)
        st.rerun()

# Full Original & Optimized Prompt cards (with built-in copy icon)
p1, p2 = st.columns(2, gap="large")
with p1:
    with st.container(border=True):
        st.markdown(
            f"**Original Prompt** · Score: `{float(sel_rec.get('overall_score', 0.0)):.1f}%` · Grade: `{sel_rec.get('grade', 'N/A')}`"
        )
        st.code(sel_rec.get("prompt_text", ""), language="text")
with p2:
    with st.container(border=True):
        if opts:
            latest_opt = opts[-1]
            st.markdown(
                f"**Optimized Prompt** · Score: `{float(latest_opt.get('optimized_score', 0.0)):.1f}%` · "
                f"Pattern: `{latest_opt.get('prompting_technique', 'N/A')}`"
            )
            st.code(latest_opt.get("optimized_text", ""), language="text")
        else:
            st.markdown("**Optimized Prompt**")
            st.info("No optimized prompt was generated for this record.")

d1, d2 = st.columns(2, gap="large")
with d1:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">7-Dimension Prompt Metrics</div>', unsafe_allow_html=True)
        metrics = sel_rec.get("metrics") or {}
        for k in METRIC_LABELS:
            render_metric_bar(k, float(metrics.get(k, 0.0)))
with d2:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Detected Weaknesses &amp; Feedback</div>', unsafe_allow_html=True)
        render_weaknesses_list(sel_rec.get("weaknesses") or [])
        st.divider()
        st.markdown("**User Feedback**")
        if fbs:
            for fb in fbs:
                st.markdown(f"- Rating: `{fb.get('rating')}/5` — {fb.get('comments') or 'No comment'}")
        else:
            st.caption("No feedback submitted for this prompt.")

if resps:
    with st.expander(f"LLM Evaluation Details ({len(resps)})", expanded=False):
        for resp in resps:
            st.markdown(
                f"**Model:** `{resp.get('model_name')}` | **Overall:** `{resp.get('overall_score')}%` | "
                f"**Improvement:** `{resp.get('improvement')}` | **Better:** `{resp.get('better_response')}`"
            )
