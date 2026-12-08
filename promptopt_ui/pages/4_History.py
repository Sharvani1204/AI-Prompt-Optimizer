import pandas as pd
import streamlit as st
from utils.ui import render_header, render_stepper
import api_client

render_header("Optimization History", "Browse past optimization runs, score lifts, and stored records.")
render_stepper(active_stage=3)

if st.button("Refresh History", type="primary"):
    with st.spinner("Loading history..."):
        try:
            st.session_state["history_rows"] = api_client.get_history()
        except api_client.APIClientError as err:
            st.error(str(err))

rows = st.session_state.get("history_rows")
if rows is None:
    try:
        rows = api_client.get_history()
        st.session_state["history_rows"] = rows
    except api_client.APIClientError as err:
        st.error(str(err))
        rows = []

if not rows:
    st.info("No historical runs found.")
    st.stop()

# LLM filter
llms = ["All"] + sorted({str(r.get("target_llm", "Unknown")) for r in rows})
selected_llm = st.selectbox("Filter by LLM", llms)
filtered = rows if selected_llm == "All" else [r for r in rows if str(r.get("target_llm", "")) == selected_llm]

# 4 computed tiles
runs_shown = len(filtered)
lifts = [float(r.get("final_score", 0)) - float(r.get("initial_score", 0)) for r in filtered]
avg_lift = sum(lifts) / runs_shown if runs_shown else 0.0
tau = st.session_state.get("tau", 75)
sent_as_is = sum(1 for r in filtered if float(r.get("initial_score", 0)) >= tau)
ratings = [float(r["rating"]) for r in filtered if r.get("rating") is not None]
avg_rating = sum(ratings) / len(ratings) if ratings else 0.0

t1, t2, t3, t4 = st.columns(4)
t1.metric("Runs Shown", str(runs_shown))
t2.metric("Average Score Lift", f"{avg_lift:+.1f}")
t3.metric("Runs Sent As-Is (score >= tau)", str(sent_as_is))
t4.metric("Average Rating", f"{avg_rating:.1f} / 5" if ratings else "N/A")

# Dataframe with row selection
table_data = []
for r in filtered:
    init_s = float(r.get("initial_score", 0))
    fin_s = float(r.get("final_score", init_s))
    status_note = "sent as-is" if init_s >= tau else f"{init_s:.1f} -> {fin_s:.1f}"
    table_data.append({
        "run_id": r.get("id"),
        "time": r.get("created_at", ""),
        "prompt": str(r.get("prompt_text", ""))[:60],
        "LLM": r.get("target_llm", "GPT"),
        "score before -> after": status_note,
        "pattern": r.get("pattern", "Zero-Shot"),
        "iterations": r.get("iterations", 0),
        "cost change": r.get("cost_change", "N/A"),
    })

df = pd.DataFrame(table_data)
event = st.dataframe(df, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row")

selected_indices = event.selection.rows if event and hasattr(event, "selection") else []
if selected_indices:
    sel_run = filtered[selected_indices[0]]
    st.subheader(f"Run #{sel_run.get('id')} Details")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Original Prompt**")
        st.code(sel_run.get("prompt_text", ""), language="text")
    with c2:
        st.markdown("**Optimized Prompt**")
        st.code(sel_run.get("optimized_prompt", sel_run.get("prompt_text", "")), language="text")
    st.markdown(f"**Feedback:** Rating `{sel_run.get('rating', 'N/A')}` — {sel_run.get('comment', 'No comment')}")
    with st.expander("Stored Records (JSON)"):
        st.json(sel_run)
