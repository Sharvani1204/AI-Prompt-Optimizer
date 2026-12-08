import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils.ui import render_header, render_stepper
import api_client

render_header("Optimization Run", "Bayesian search convergence, candidate evaluations, and text-feedback refinement.")
render_stepper(active_stage=2)

opt = st.session_state.get("optimization")
if not opt:
    st.info("No optimization run found. Start from the Workbench page and click 'Optimize prompt'.")
    st.stop()

# 1. Four stat tiles
init_score = float(opt.get("initial_score", 0.0))
final_score = float(opt.get("final_score", 0.0))
calls_used = opt.get("calls_used", len(opt.get("candidates", [])))
call_budget = opt.get("call_budget", st.session_state.get("call_budget", 12))
intent_sim = float(opt.get("intent_similarity", 0.85))
pattern = opt.get("pattern", "Zero-Shot")

t1, t2, t3, t4 = st.columns(4)
t1.metric("Score (Before -> After)", f"{init_score:.1f} -> {final_score:.1f}", delta=f"{final_score - init_score:+.1f}")
t2.metric("Calls Used / Budget", f"{calls_used} / {call_budget}")
t3.metric("Intent Similarity (floor 0.80)", f"{intent_sim:.2f}")
t4.metric("Chosen Pattern", pattern)

# 2. Main 2-column layout: Chart + Table (left) | Stop rules, Pattern, Hyperparams (right)
left_col, right_col = st.columns([2.0, 1.0], gap="large")
candidates = opt.get("candidates", [])

with left_col:
    st.subheader("Search convergence")
    if candidates:
        iters = [c["iteration"] for c in candidates]
        scores = [float(c["score"]) for c in candidates]
        sources = [c.get("source", "Bayesian") for c in candidates]
        statuses = [c.get("status", "not_better") for c in candidates]

        best_so_far = []
        cur_best = init_score
        for s in scores:
            cur_best = max(cur_best, s)
            best_so_far.append(cur_best)

        fig = go.Figure()
        # Shaded refinement phase
        ref_iters = [i for i, src in zip(iters, sources) if src.lower() == "refinement"]
        if ref_iters:
            fig.add_vrect(
                x0=min(ref_iters) - 0.4,
                x1=max(ref_iters) + 0.4,
                fillcolor="#EEF2FC",
                opacity=0.6,
                layer="below",
                line_width=0,
                annotation_text="Refinement (text feedback, not model gradients)",
                annotation_position="top left",
            )

        fig.add_trace(
            go.Scatter(
                x=iters,
                y=best_so_far,
                mode="lines",
                name="Best so far",
                line=dict(color="#2352D8", width=2.5),
            )
        )

        # Filled markers for new_best, hollow for not_better
        new_best_x = [i for i, st_val in zip(iters, statuses) if st_val == "new_best"]
        new_best_y = [s for s, st_val in zip(scores, statuses) if st_val == "new_best"]
        not_better_x = [i for i, st_val in zip(iters, statuses) if st_val != "new_best"]
        not_better_y = [s for s, st_val in zip(scores, statuses) if st_val != "new_best"]

        fig.add_trace(
            go.Scatter(
                x=new_best_x,
                y=new_best_y,
                mode="markers",
                name="New best",
                marker=dict(color="#0B6B5F", size=9, symbol="circle"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=not_better_x,
                y=not_better_y,
                mode="markers",
                name="Not better",
                marker=dict(color="#FFFFFF", size=9, symbol="circle", line=dict(color="#9A4605", width=2)),
            )
        )

        tau_val = st.session_state.get("tau", 75)
        target_val = st.session_state.get("target_score", 80)
        fig.add_hline(y=tau_val, line_dash="dash", line_color="#9A4605", annotation_text=f"tau ({tau_val})")
        fig.add_hline(y=target_val, line_dash="dash", line_color="#0B6B5F", annotation_text=f"target ({target_val})")

        fig.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(family="Inter, sans-serif", color="#1A1F2B"),
            margin=dict(l=20, r=20, t=30, b=20),
            height=300,
            xaxis_title="Iteration",
            yaxis_title="Score",
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Evaluated Candidates")
        df = pd.DataFrame(candidates)
        cols = [c for c in ["iteration", "source", "strategy", "pattern", "tokens", "score", "similarity", "status"] if c in df.columns]

        def _highlight_selected(row):
            idx = row.name
            is_sel = candidates[idx].get("selected", False) if idx < len(candidates) else False
            return ["background-color: #EEF2FC; font-weight: 600;" if is_sel else "" for _ in row]

        st.dataframe(df[cols].style.apply(_highlight_selected, axis=1), use_container_width=True, hide_index=True)

with right_col:
    st.markdown(
        f"""
        <div class="po-card">
            <div class="po-card-title">Stop Rules</div>
            <p style="font-size:13px; margin:0;">Fired: <span class="po-pill po-pill-ok">{opt.get('stop_rule_fired', 'budget_exhausted')}</span></p>
        </div>
        <div class="po-card">
            <div class="po-card-title">Pattern Selection</div>
            <p style="font-size:13px; margin-bottom:6px;"><span class="po-pill po-pill-accent">{pattern}</span></p>
            <p style="font-size:13px; color:#626B7B; margin:0;">{opt.get('pattern_reason', 'Selected based on task category and examples.')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="po-card"><div class="po-card-title">Hyperparameters (Read-Only)</div>', unsafe_allow_html=True)
    st.json(opt.get("hyperparameters", {"tau": st.session_state.get("tau", 75), "call_budget": call_budget}))
    st.markdown("</div>", unsafe_allow_html=True)

# 3. Bottom: Refinement rounds
st.subheader("Refinement Rounds (text feedback, not model gradients)")
rounds = opt.get("refinement_rounds", [])
if not rounds:
    st.info("No textual refinement rounds were required.")
else:
    for r in rounds:
        sb = float(r.get("score_before", 0))
        sa = float(r.get("score_after", 0))
        removed = r.get("removed_text", "")
        added = r.get("added_text", "")
        rem_html = f'<span style="text-decoration:line-through; color:#9A4605;">{removed}</span> ' if removed else ""
        add_html = f'<span style="text-decoration:underline; color:#0B6B5F;">{added}</span>' if added else ""
        st.markdown(
            f"""
            <div class="po-card">
                <div class="po-card-title">Round {r.get('round')} | Score: {sb:.1f} -> {sa:.1f} ({sa - sb:+.1f})</div>
                <p style="font-size:13px; margin-bottom:8px;"><strong>Critic feedback:</strong> {r.get('critic_feedback', '')}</p>
                <p class="mono" style="font-size:12px; margin:0;">{rem_html}{add_html}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

# 4. Primary button
llm_name = st.session_state.get("target_llm", "GPT")
if st.button(f"Run on {llm_name} and compare", type="primary"):
    with st.spinner(f"Running original and optimized prompts on {llm_name}..."):
        try:
            st.session_state["original_generation"] = api_client.generate_response(
                st.session_state["prompt"], provider=llm_name
            )
            st.session_state["optimized_generation"] = api_client.generate_response(
                opt.get("optimized_prompt", ""), provider=llm_name
            )
            st.switch_page("pages/3_Compare.py")
        except api_client.APIClientError as err:
            st.error(str(err))
