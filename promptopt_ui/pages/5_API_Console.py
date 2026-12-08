import json
import os
import time
import streamlit as st
from utils.ui import render_header
import api_client

render_header("API Console", "Inspect raw FastAPI endpoints, cURL commands, and adapter status.")
st.info("Note: Default payloads below are illustrative until matched to the Pydantic models in api.py.")

SAMPLE_PAYLOADS = {
    "/analyze": {"prompt": "Explain Bayesian optimization.", "task_category": "General"},
    "/optimize": {"prompt": "Explain Bayesian optimization.", "target_llm": "GPT", "tau": 75, "call_budget": 12, "target_score": 80},
    "/generate": {"prompt": "Explain Bayesian optimization.", "provider": "GPT"},
    "/evaluate": {"original_prompt": "p1", "optimized_prompt": "p2", "original_response": "r1", "optimized_response": "r2"},
    "/feedback": {"prompt_id": 1, "rating": 5, "comment": "Clear and structured."},
    "/history": {},
}

left, right = st.columns([1.4, 1.0], gap="large")

with left:
    endpoint = st.selectbox("Endpoint", list(SAMPLE_PAYLOADS.keys()))
    payload_str = st.text_area(
        "Request JSON",
        value=json.dumps(SAMPLE_PAYLOADS[endpoint], indent=2),
        height=160,
    )

    if st.button("Send request", type="primary"):
        t0 = time.perf_counter()
        try:
            if endpoint == "/history":
                res = api_client.get_history()
            elif endpoint == "/analyze":
                p = json.loads(payload_str)
                res = api_client.analyze_prompt(**p)
            elif endpoint == "/optimize":
                p = json.loads(payload_str)
                res = api_client.optimize_prompt(**p)
            elif endpoint == "/generate":
                p = json.loads(payload_str)
                res = api_client.generate_response(**p)
            elif endpoint == "/evaluate":
                p = json.loads(payload_str)
                res = api_client.evaluate_responses(**p)
            else:
                p = json.loads(payload_str)
                res = api_client.submit_feedback(**p)
            latency_ms = (time.perf_counter() - t0) * 1000
            st.markdown(f'<span class="po-pill po-pill-ok">200 OK</span> <span class="mono">{latency_ms:.1f} ms</span>', unsafe_allow_html=True)
            st.code(json.dumps(res, indent=2), language="json")
        except json.JSONDecodeError as err:
            st.error(f"Invalid JSON: {err}")
        except Exception as err:
            st.error(str(err))

    method = "GET" if endpoint == "/history" else "POST"
    curl_cmd = f'curl -X {method} "{api_client.BASE_URL}{endpoint}" -H "Content-Type: application/json"'
    if method == "POST":
        curl_cmd += f" -d '{payload_str.replace(chr(10), ' ')}'"
    st.subheader("cURL")
    st.code(curl_cmd, language="bash")

with right:
    st.markdown(
        f"""
        <div class="po-card">
            <div class="po-card-title">Mode & Backend</div>
            <p class="mono" style="font-size:12px;">URL: {api_client.BASE_URL}<br>USE_MOCKS: {api_client.USE_MOCKS}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="po-card"><div class="po-card-title">LLM Adapter Status</div>', unsafe_allow_html=True)
    for name, env_var in [("GPT (OpenAI)", "OPENAI_API_KEY"), ("Gemini", "GEMINI_API_KEY"), ("Claude", "ANTHROPIC_API_KEY"), ("Llama", "GROQ_API_KEY")]:
        has_key = bool(os.environ.get(env_var))
        pill = '<span class="po-pill po-pill-ok">KEY SET</span>' if has_key else '<span class="po-pill po-pill-warn">SIMULATED</span>'
        st.markdown(f"{name}: {pill}", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        """
        <div class="po-card">
            <div class="po-card-title">SQLite Database Tables</div>
            <ul class="mono" style="font-size:12px; margin:0; padding-left:18px;">
                <li>prompts</li>
                <li>optimized_prompts</li>
                <li>responses</li>
                <li>feedbacks</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
