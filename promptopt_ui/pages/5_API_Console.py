import json
import os
from html import escape
import streamlit as st
from utils.ui import PALETTE, init_session_state, render_header
import api_client

init_session_state()

render_header(
    "API Console",
    "Test FastAPI endpoints, inspect request/response JSON payloads, status codes, and response latency.",
    icon_name="terminal-square",
)

ENDPOINTS = {
    "GET /health": {
        "method": "GET",
        "path": "/health",
        "description": "Checks FastAPI service health and active Member 1, 2, 3 modules.",
        "payload": None,
        "params": {},
    },
    "POST /analyze": {
        "method": "POST",
        "path": "/analyze",
        "description": "Member 1: Analyzes prompt quality across 7 metrics, calculates score/grade, and detects weaknesses.",
        "payload": {"prompt": "Explain Bayesian optimization for hyperparameter tuning."},
        "params": None,
    },
    "POST /optimize": {
        "method": "POST",
        "path": "/optimize",
        "description": "Member 2: Runs candidate generation, Bayesian search, and gradient-inspired refinement.",
        "payload": {
            "prompt": "Explain Bayesian optimization for hyperparameter tuning.",
            "quality_threshold": 85.0,
            "max_iterations": 10,
        },
        "params": None,
    },
    "POST /generate": {
        "method": "POST",
        "path": "/generate",
        "description": "Dispatches prompt to GPT, Gemini, Claude, or Llama (with simulated fallback when no key is set).",
        "payload": {
            "prompt": "Explain Bayesian optimization for hyperparameter tuning.",
            "model_name": "gpt-4o",
            "is_optimized": False,
        },
        "params": None,
    },
    "POST /evaluate": {
        "method": "POST",
        "path": "/evaluate",
        "description": "Member 1: Evaluates original vs. optimized LLM responses across semantic and structural metrics.",
        "payload": {
            "model_name": "gpt-4o",
            "original_response": "Bayesian optimization uses probability to optimize functions.",
            "optimized_response": "### Bayesian Optimization\n1. Builds a surrogate model.\n2. Balances exploration and exploitation via an acquisition function.",
        },
        "params": None,
    },
    "POST /feedback": {
        "method": "POST",
        "path": "/feedback",
        "description": "Stores user rating (1-5) and qualitative comments in SQLite.",
        "payload": {"prompt_id": 1, "rating": 5, "comments": "Clear and structured output."},
        "params": None,
    },
    "GET /history": {
        "method": "GET",
        "path": "/history",
        "description": "Retrieves historical prompt records, optimizations, evaluations, and feedback from SQLite.",
        "payload": None,
        "params": {"limit": 10},
    },
}


def _redact_secrets(obj):
    if isinstance(obj, dict):
        return {
            k: ("***REDACTED***" if any(s in k.lower() for s in ("key", "secret", "password", "token")) else _redact_secrets(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_redact_secrets(item) for item in obj]
    return obj


left, right = st.columns([1.6, 1.0], gap="large")

with left:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Request Builder</div>', unsafe_allow_html=True)
        selected_ep = st.selectbox("Select Endpoint", list(ENDPOINTS.keys()))
        spec = ENDPOINTS[selected_ep]
        method = spec["method"]
        path = spec["path"]
        base_url = api_client.get_base_url()

        method_badge = (
            '<span class="po-pill po-pill-ok">GET</span>'
            if method == "GET"
            else '<span class="po-pill po-pill-accent">POST</span>'
        )
        st.markdown(
            f"{method_badge} <code>{escape(base_url + path)}</code>",
            unsafe_allow_html=True,
        )
        st.caption(spec["description"])

        payload_obj = None
        params_obj = None
        payload_text = ""

        if method == "POST":
            payload_text = st.text_area(
                "Request Body (JSON)",
                value=json.dumps(spec["payload"], indent=2),
                height=190,
                key=f"api_body_{selected_ep}",
            )
            st.caption("Never paste secret API keys into the console request body; provider keys are read safely from environment/session config.")
        elif path == "/history":
            limit_val = st.number_input("Query Parameter: limit", min_value=1, max_value=200, value=10)
            params_obj = {"limit": int(limit_val)}

        send_clicked = st.button("Send Request", type="primary", use_container_width=True)

    # Response Panel
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Response Inspector</div>', unsafe_allow_html=True)
        if send_clicked:
            parse_error = None
            if method == "POST":
                try:
                    payload_obj = json.loads(payload_text)
                    if isinstance(payload_obj, dict) and "api_key" in payload_obj:
                        payload_obj.pop("api_key", None)
                except json.JSONDecodeError as exc:
                    parse_error = f"Invalid JSON request body: {exc}"

            if parse_error:
                st.error(parse_error)
            else:
                status_code, elapsed_ms, body, err_msg = api_client.raw_request(
                    method=method,
                    endpoint=path,
                    payload=payload_obj,
                    params=params_obj,
                )
                st.session_state["api_console_last"] = {
                    "endpoint": selected_ep,
                    "status_code": status_code,
                    "elapsed_ms": elapsed_ms,
                    "body": body,
                    "error": err_msg,
                }

        last = st.session_state.get("api_console_last")
        if not last:
            st.info("Click 'Send Request' to execute a live call against the FastAPI backend.")
        else:
            sc = last.get("status_code")
            ms = last.get("elapsed_ms", 0.0)
            err = last.get("error")

            if err:
                st.markdown(
                    f'<span class="po-pill po-pill-error">CONNECTION ERROR</span> '
                    f'<span class="po-pill">Time: {ms:.1f} ms</span>',
                    unsafe_allow_html=True,
                )
                st.error(err)
            else:
                if sc is not None and 200 <= sc < 300:
                    pill_cls = "po-pill-ok"
                elif sc is not None and 400 <= sc < 500:
                    pill_cls = "po-pill-warn"
                else:
                    pill_cls = "po-pill-error"
                st.markdown(
                    f'<span class="po-pill {pill_cls}">Status: {sc}</span> '
                    f'<span class="po-pill">Response Time: {ms:.1f} ms</span>',
                    unsafe_allow_html=True,
                )
                body = last.get("body")
                if isinstance(body, (dict, list)):
                    st.code(json.dumps(_redact_secrets(body), indent=2), language="json")
                else:
                    st.code(str(body), language="text")

    # cURL Preview (redacted)
    with st.container(border=True):
        st.markdown('<div class="po-card-title">cURL Command</div>', unsafe_allow_html=True)
        if method == "GET":
            q_suffix = f"?limit={params_obj['limit']}" if params_obj else ""
            curl_cmd = f'curl -X GET "{base_url}{path}{q_suffix}"'
        else:
            try:
                sanitized = json.dumps(_redact_secrets(json.loads(payload_text)))
            except Exception:
                sanitized = payload_text.replace("\n", " ")
            curl_cmd = (
                f'curl -X POST "{base_url}{path}" '
                f'-H "Content-Type: application/json" '
                f"-d '{sanitized}'"
            )
        st.code(curl_cmd, language="bash")

with right:
    with st.container(border=True):
        st.markdown('<div class="po-card-title">Backend Endpoint Configuration</div>', unsafe_allow_html=True)
        st.markdown(
            f"<p class='mono' style='font-size:12px; margin-bottom:6px;'>"
            f"Base URL: {escape(api_client.get_base_url())}<br>"
            f"Mock Mode (USE_MOCKS): {api_client.USE_MOCKS}</p>",
            unsafe_allow_html=True,
        )
        if st.button("Ping /health", use_container_width=True):
            try:
                health = api_client.check_health()
                st.success(f"Connected: {health.get('service')} ({health.get('status')})")
            except api_client.APIClientError as exc:
                st.error(str(exc))

    with st.container(border=True):
        st.markdown('<div class="po-card-title">Provider Key Status (Secrets Hidden)</div>', unsafe_allow_html=True)
        for label, env_var in [
            ("GPT (OpenAI)", "OPENAI_API_KEY"),
            ("Gemini (Google)", "GEMINI_API_KEY"),
            ("Claude (Anthropic)", "ANTHROPIC_API_KEY"),
            ("Llama (Groq)", "GROQ_API_KEY"),
        ]:
            has_env = bool(os.environ.get(env_var))
            has_sess = bool(st.session_state.get("api_keys", {}).get(env_var))
            if has_env or has_sess:
                pill = '<span class="po-pill po-pill-ok">Configured</span>'
            else:
                pill = '<span class="po-pill po-pill-warn">Not Set (Simulated)</span>'
            st.markdown(f"<p style='font-size:13px; margin:6px 0;'>{label}: {pill}</p>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<div class="po-card-title">SQLite Persistence Schema</div>', unsafe_allow_html=True)
        db_info = api_client.check_db_status()
        counts = db_info.get("counts", {})
        for tbl in ("prompts", "optimized_prompts", "responses", "feedbacks"):
            cnt_txt = f"{counts[tbl]} row(s)" if tbl in counts else "Not initialized"
            st.markdown(f"- `{tbl}`: {cnt_txt}")
