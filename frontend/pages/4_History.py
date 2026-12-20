from datetime import date, datetime
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st
from utils.ui import init_session_state, render_empty_state, render_header
from components import METRIC_LABELS, render_metric_bar, render_weaknesses_list
import api_client

init_session_state()

render_header(
    "History",
    "Search and filter stored prompt analyses, optimization runs, LLM evaluations, and user feedback.",
    icon_name="history",
)

if not st.session_state.get("authenticated"):
    render_empty_state(
        "Sign in to view your optimization history",
        "You're currently browsing in Guest Mode. Sign in or create an account to save and inspect your personal optimization history.",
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


def _derive_llm(rec: Dict[str, Any]) -> str:
    resps = rec.get("responses") or []
    if resps:
        return api_client.friendly_llm_name(resps[-1].get("model_name", ""))
    return "Unspecified"


def _derive_status(rec: Dict[str, Any]) -> str:
    if rec.get("responses"):
        return "Evaluated"
    if rec.get("optimizations"):
        return "Optimized"
    return "Analyzed"


top_c1, top_c2 = st.columns([3.5, 1.0])
with top_c2:
    if st.button("Refresh History", type="primary", use_container_width=True):
        st.session_state.pop("history_rows", None)

limit = int(st.session_state.get("settings", {}).get("history_limit", 50))
try:
    rows: List[Dict[str, Any]] = api_client.get_history(limit=limit)
    st.session_state["history_rows"] = rows
except api_client.APIClientError as err:
    st.error(str(err))
    rows = st.session_state.get("history_rows", [])

if not rows:
    render_empty_state(
        "No historical records found",
        "Analyze or optimize a prompt in New Optimization to populate the SQLite database.",
        icon_name="history",
    )
    st.stop()

# Filters: Search, Target LLM, Date range
f1, f2, f3 = st.columns([2.0, 1.1, 1.3])
search_query = f1.text_input("Search Prompts", placeholder="Search original or optimized prompt text...")

llm_choices = ["All"] + sorted({_derive_llm(r) for r in rows})
selected_llm = f2.selectbox("Filter by Target LLM", llm_choices)

parsed_dates = [d for d in (_parse_date(r.get("created_at")) for r in rows) if d is not None]
min_d = min(parsed_dates) if parsed_dates else date.today()
max_d = max(parsed_dates) if parsed_dates else date.today()
date_range = f3.date_input("Filter by Date", value=(min_d, max_d))

filtered: List[Dict[str, Any]] = []
for r in rows:
    if selected_llm != "All" and _derive_llm(r) != selected_llm:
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
        opt_txts = " ".join(str(o.get("optimized_text", "")).lower() for o in r.get("optimizations", []))
        if q not in orig_txt and q not in opt_txts:
            continue

    filtered.append(r)

# Summary stats computed strictly from filtered DB records
total_filtered = len(filtered)
opt_count = sum(1 for r in filtered if r.get("optimizations"))
lifts = [
    float(r["optimizations"][-1].get("optimized_score", 0.0)) - float(r.get("overall_score", 0.0))
    for r in filtered
    if r.get("optimizations") and r["optimizations"][-1].get("optimized_score") is not None
]
all_ratings = [float(f["rating"]) for r in filtered for f in r.get("feedbacks", []) if f.get("rating") is not None]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Records Shown", str(total_filtered))
m2.metric("Optimized Runs", str(opt_count))
m3.metric("Average Score Lift", f"{sum(lifts) / len(lifts):+.1f}%" if lifts else "N/A")
m4.metric("Average User Rating", f"{sum(all_ratings) / len(all_ratings):.1f} / 5" if all_ratings else "N/A")

if not filtered:
    render_empty_state(
        "No matching history records",
        "Adjust your search query, LLM filter, or date range.",
        icon_name="history",
    )
    st.stop()

# Table view
table_data = []
for r in filtered:
    opts = r.get("optimizations") or []
    orig_txt = str(r.get("prompt_text", "")).replace("\n", " ").strip()
    opt_txt = str(opts[-1].get("optimized_text", "")).replace("\n", " ").strip() if opts else "—"
    base_score = float(r.get("overall_score", 0.0))
    if opts and opts[-1].get("optimized_score") is not None:
        score_txt = f"{base_score:.1f}% -> {float(opts[-1]['optimized_score']):.1f}%"
    else:
        score_txt = f"{base_score:.1f}%"

    table_data.append(
        {
            "ID": r.get("id"),
            "Date / Time": str(r.get("created_at", ""))[:16].replace("T", " "),
            "Original Prompt": (orig_txt[:60] + "...") if len(orig_txt) > 60 else orig_txt,
            "Optimized Prompt": (opt_txt[:60] + "...") if len(opt_txt) > 60 else opt_txt,
            "Target LLM": _derive_llm(r),
            "Score": score_txt,
            "Run Status": _derive_status(r),
        }
    )

df = pd.DataFrame(table_data)
event = st.dataframe(
    df,
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="multi-row",
)
selected_indices = event.selection.rows if event and hasattr(event, "selection") else []

del_c1, del_c2 = st.columns([3.5, 1.0])
with del_c2:
    if st.button("Delete Selected", disabled=not selected_indices, use_container_width=True):
        ids_to_delete = [int(filtered[i]["id"]) for i in selected_indices if filtered[i].get("id") is not None]
        try:
            count = api_client.delete_history_records(ids_to_delete)
            st.toast(f"Deleted {count} record(s) from database.")
            st.rerun()
        except api_client.APIClientError as err:
            st.error(str(err))

# Determine selected record (table row selection OR Dashboard deep-link OR dropdown)
record_labels = [
    f"#{r.get('id')} · {str(r.get('prompt_text', ''))[:55].replace(chr(10), ' ')} [{_derive_status(r)}]"
    for r in filtered
]

selected_indices = event.selection.rows if event and hasattr(event, "selection") else []
default_idx = 0
if selected_indices:
    default_idx = selected_indices[0]
elif st.session_state.get("selected_history_id") is not None:
    target_id = st.session_state.get("selected_history_id")
    for idx, r in enumerate(filtered):
        if r.get("id") == target_id:
            default_idx = idx
            break

chosen_label = st.selectbox("View Details for Record", options=record_labels, index=default_idx)
sel_rec = filtered[record_labels.index(chosen_label)]
st.session_state["selected_history_id"] = sel_rec.get("id")

st.divider()
st.subheader(f"Record #{sel_rec.get('id')} Details ({_derive_status(sel_rec)})")

opts = sel_rec.get("optimizations") or []
resps = sel_rec.get("responses") or []
fbs = sel_rec.get("feedbacks") or []

# Action buttons
act1, act2, act3, _ = st.columns([1.2, 1.3, 1.3, 1.2])
with act1:
    if st.button("Reuse Original Prompt", type="primary", use_container_width=True):
        st.session_state["prompt"] = sel_rec.get("prompt_text", "")
        st.session_state["prompt_name"] = f"Reused #{sel_rec.get('id')}"
        st.session_state["analysis"] = None
        st.session_state["optimization"] = None
        st.session_state["active_view"] = "New Optimization"
        st.rerun()
with act2:
    if opts and st.button("Open in Optimization Runs", use_container_width=True):
        st.session_state["selected_run_id"] = sel_rec.get("id")
        st.session_state["active_view"] = "Optimization Runs"
        st.rerun()
with act3:
    if opts and st.button("Reuse Optimized Prompt", use_container_width=True):
        st.session_state["prompt"] = opts[-1].get("optimized_text", "")
        st.session_state["prompt_name"] = f"Optimized #{sel_rec.get('id')}"
        st.session_state["analysis"] = None
        st.session_state["optimization"] = None
        st.session_state["active_view"] = "New Optimization"
        st.rerun()

# Prompt text comparison
p1, p2 = st.columns(2, gap="large")
with p1:
    with st.container(border=True):
        st.markdown(
            f"**Original Prompt** (`Score: {float(sel_rec.get('overall_score', 0.0)):.1f} · Grade: {sel_rec.get('grade', 'N/A')}`)"
        )
        st.code(sel_rec.get("prompt_text", ""), language="text")
with p2:
    with st.container(border=True):
        if opts:
            latest_opt = opts[-1]
            st.markdown(
                f"**Optimized Prompt** (`Score: {float(latest_opt.get('optimized_score', 0.0)):.1f} · "
                f"Technique: {latest_opt.get('prompting_technique', 'Zero-Shot')}`)"
            )
            st.code(latest_opt.get("optimized_text", ""), language="text")
        else:
            st.markdown("**Optimized Prompt**")
            st.info("This prompt was analyzed but has no stored optimization run yet.")

# Analysis metrics & weaknesses
d1, d2 = st.columns(2, gap="large")
with d1:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Stored 7-Dimension Prompt Metrics</div>', unsafe_allow_html=True)
        metrics = sel_rec.get("metrics") or {}
        for k in METRIC_LABELS:
            render_metric_bar(k, float(metrics.get(k, 0.0)))
with d2:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Detected Weaknesses & Feedback</div>', unsafe_allow_html=True)
        render_weaknesses_list(sel_rec.get("weaknesses") or [])
        st.divider()
        st.markdown("**User Feedback**")
        if fbs:
            for fb in fbs:
                st.markdown(f"- Rating: `{fb.get('rating')}/5` — {fb.get('comments') or 'No comment'}")
        else:
            st.caption("No feedback submitted for this prompt.")

if resps:
    with st.expander(f"Stored LLM Response Evaluations ({len(resps)})", expanded=False):
        for resp in resps:
            st.markdown(
                f"**Model:** `{resp.get('model_name')}` | **Overall:** `{resp.get('overall_score')}` | "
                f"**Improvement:** `{resp.get('improvement')}` | **Better:** `{resp.get('better_response')}`"
            )
