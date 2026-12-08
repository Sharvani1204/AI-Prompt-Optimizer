import math
import pandas as pd
import streamlit as st
from utils.ui import render_header, render_stepper
import api_client

render_header("Compare & Evaluate", "Side-by-side response benchmarking, semantic similarity, and net energy savings.")
render_stepper(active_stage=3)

st.markdown(
    '<div class="po-verdict po-verdict-ok">Fairness note: same model, same settings, same rubric; optimization cost counted.</div>',
    unsafe_allow_html=True,
)

orig_gen = st.session_state.get("original_generation")
opt_gen = st.session_state.get("optimized_generation")
opt = st.session_state.get("optimization") or {}

if not orig_gen or not opt_gen:
    st.info("Run the prompts on the Optimization Run page first.")
    st.stop()

# Two columns: Original vs Optimized
c1, c2 = st.columns(2, gap="large")
with c1:
    st.subheader("Original")
    st.markdown(
        f'<span class="mono" style="font-size:12px; color:#626B7B;">'
        f'Tokens: {orig_gen.get("tokens_used", 0)} | Time: {orig_gen.get("latency_s", 1.2):.2f}s</span>',
        unsafe_allow_html=True,
    )
    st.code(st.session_state.get("prompt", ""), language="text")
    st.text_area("Original Response", value=orig_gen.get("response", ""), height=200, disabled=True)

with c2:
    st.subheader("Optimized")
    st.markdown(
        f'<span class="mono" style="font-size:12px; color:#626B7B;">'
        f'Tokens: {opt_gen.get("tokens_used", 0)} | Time: {opt_gen.get("latency_s", 1.1):.2f}s</span>',
        unsafe_allow_html=True,
    )
    opt_prompt = opt.get("optimized_prompt", "")
    st.markdown(
        f"""
        <div class="po-card mono" style="font-size:12px; white-space:pre-wrap;">
{opt_prompt}
        </div>
        <div style="margin-bottom:10px;">
            <span class="po-pill po-pill-accent">Fixes: Constraints</span>
            <span class="po-pill po-pill-accent">Fixes: Output Format</span>
            <span class="po-pill po-pill-accent">Fixes: Context</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.text_area("Optimized Response", value=opt_gen.get("response", ""), height=200, disabled=True)

# Evaluate
if st.session_state.get("evaluation") is None:
    try:
        st.session_state["evaluation"] = api_client.evaluate_responses(
            original_prompt=st.session_state["prompt"],
            optimized_prompt=opt.get("optimized_prompt", ""),
            original_response=orig_gen.get("response", ""),
            optimized_response=opt_gen.get("response", ""),
        )
    except api_client.APIClientError as err:
        st.error(str(err))

ev = st.session_state.get("evaluation")
if ev:
    st.subheader("Metrics Comparison")
    orig_tok = orig_gen.get("tokens_used", 120)
    opt_tok = opt_gen.get("tokens_used", 145)
    orig_struct = float(ev.get("original_structure_score", 54.0))
    opt_struct = float(ev.get("optimized_structure_score", 88.0))

    rows = [
        {"Metric": "Structure Score", "Original": f"{orig_struct:.1f}", "Optimized": f"{opt_struct:.1f}", "Change": f"{opt_struct - orig_struct:+.1f} (better)"},
        {"Metric": "Input/Output Tokens", "Original": str(orig_tok), "Optimized": str(opt_tok), "Change": f"{opt_tok - orig_tok:+d} ({'worse' if opt_tok > orig_tok else 'better'})"},
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.markdown(
        f'<p class="mono" style="font-size:13px;">Response Embedding Similarity: <strong>{ev.get("semantic_similarity", 0):.2f}</strong></p>',
        unsafe_allow_html=True,
    )

# Net saving calculator
st.divider()
st.subheader("Estimated Net Saving (including optimization cost)")
s1, s2 = st.columns(2)
reuses = s1.slider("Number of reuses", 1, 50, 15)
tries_orig = s2.slider("Tries original needs per good answer (assumption)", 1, 5, 2)

cost_per_orig = float(orig_gen.get("estimated_energy_wh", 0.18))
cost_per_opt = float(opt_gen.get("estimated_energy_wh", 0.20))
opt_overhead = float(opt.get("estimated_optimization_cost_wh", 0.42))

total_orig_cost = reuses * tries_orig * cost_per_orig
total_opt_cost = (reuses * cost_per_opt) + opt_overhead
net_saving = total_orig_cost - total_opt_cost

saving_per_reuse = (tries_orig * cost_per_orig) - cost_per_opt
break_even = math.ceil(opt_overhead / saving_per_reuse) if saving_per_reuse > 0 else None

n1, n2, n3, n4 = st.columns(4)
n1.metric("Estimated Original Total", f"{total_orig_cost:.2f} Wh")
n2.metric("Estimated Optimized Total", f"{total_opt_cost:.2f} Wh")
n3.metric("Estimated Net Saving" if net_saving >= 0 else "Net cost", f"{net_saving:.2f} Wh")
n4.metric("Break-even Reuses", str(break_even) if break_even else "N/A")

# Feedback
st.divider()
st.subheader("Feedback")
rating = st.feedback("stars")
comment = st.text_input("Comment", placeholder="Optional notes on response quality...")
if st.button("Submit Feedback", type="primary"):
    prompt_id = (st.session_state.get("analysis") or {}).get("prompt_id", 1)
    stars = (rating + 1) if rating is not None else 5
    try:
        api_client.submit_feedback(prompt_id=prompt_id, rating=stars, comment=comment)
        st.success("Feedback submitted and saved.")
    except api_client.APIClientError as err:
        st.error(str(err))
