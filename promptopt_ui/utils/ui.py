import os
import streamlit as st

CSS = """
<style>
html, body, [class*="css"] {
    font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: #2C1E18;
}
.stApp { background-color: #FAF8F5; }
.block-container { padding-top: 1.25rem !important; padding-bottom: 1.5rem !important; }
#MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; height: 0; }
.mono, code, pre, textarea { font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace !important; }

/* Choco Brown Sidebar with Teal Accent */
section[data-testid="stSidebar"] {
    background-color: #3E2723 !important;
    color: #FAF8F5 !important;
    border-right: 1px solid #4E342E;
}
section[data-testid="stSidebar"] * { color: #FAF8F5; }
section[data-testid="stSidebar"] button {
    background-color: transparent !important;
    border: 1px solid transparent !important;
    color: #EFEBE9 !important;
    text-align: left !important;
    justify-content: flex-start !important;
    border-radius: 999px !important;
    padding: 6px 12px !important;
    font-size: 13px !important;
    transition: background-color 0.15s ease, color 0.15s ease;
}
section[data-testid="stSidebar"] button:hover {
    background-color: #4E342E !important;
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] button[kind="primary"] {
    background-color: #0D9488 !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

.sb-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 4px 6px 12px 6px; border-bottom: 1px solid #5D4037; margin-bottom: 10px;
}
.sb-brand { font-size: 17px; font-weight: 700; color: #FFFFFF; letter-spacing: -0.02em; }
.sb-section-label {
    font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em;
    color: #BCAAA4; margin: 14px 0 6px 8px;
}
.sb-footer-sticky {
    position: sticky; bottom: 0; background-color: #3E2723;
    border-top: 1px solid #5D4037; padding-top: 10px; margin-top: 16px;
}

/* Header & Stepper */
.po-header { margin-bottom: 10px; }
.po-header h1 { font-size: 24px; font-weight: 700; color: #0F172A; margin: 0 0 2px 0; }
.po-header p { font-size: 13px; color: #64748B; margin: 0; }
.po-hero { text-align: center; margin: 8px 0 16px 0; }
.po-hero h1 { font-size: 30px; font-weight: 700; color: #0F172A; margin: 0 0 4px 0; letter-spacing: -0.02em; }
.po-hero p { font-size: 14px; color: #64748B; margin: 0; }

.po-stepper {
    display: flex; gap: 10px; margin-bottom: 14px; padding: 10px 14px;
    background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
}
.po-step { flex: 1; display: flex; align-items: center; gap: 8px; font-size: 13px; color: #64748B; padding: 4px 8px; border-radius: 8px; }
.po-step-num {
    width: 22px; height: 22px; border-radius: 50%; display: inline-flex; align-items: center;
    justify-content: center; font-size: 11px; font-weight: 700; background-color: #F1F5F9; color: #64748B;
}
.po-step-active { background-color: #EEF2FF; color: #4F46E5; font-weight: 600; }
.po-step-active .po-step-num { background-color: #4F46E5; color: #FFFFFF; }
.po-step-done { color: #10B981; }
.po-step-done .po-step-num { background-color: #ECFDF5; color: #10B981; border: 1px solid #10B981; }

/* Cards & Inputs */
.po-card-title {
    font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
    color: #64748B; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid #F1F5F9;
}
.po-card-danger { background-color: #FFFFFF; border: 1px solid #FCA5A5; border-radius: 12px; padding: 16px; }
textarea:focus { border-color: #0D9488 !important; box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.2) !important; }
button[kind="primary"] { background-color: #0D9488 !important; border-color: #0D9488 !important; color: #FFFFFF !important; font-weight: 600 !important; border-radius: 8px !important; }
button[kind="primary"]:hover { background-color: #0F766E !important; border-color: #0F766E !important; }

/* Pills & Metrics */
.po-pill {
    display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 600;
    padding: 2px 8px; border-radius: 999px; border: 1px solid #E6DFD5; background-color: #FAF8F5; color: #2C1E18; margin-right: 6px;
}
.po-pill-accent { background-color: #F0FDFA; border-color: #99F6E4; color: #0F766E; }
.po-pill-ok { background-color: #ECFDF5; border-color: #A7F3D0; color: #059669; }
.po-pill-warn { background-color: #FFFBEB; border-color: #FDE68A; color: #D97706; }

.po-metric-row { margin-bottom: 10px; }
.po-metric-header { display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 3px; }
.po-bar-track { width: 100%; height: 6px; background-color: #E2E8F0; border-radius: 4px; overflow: hidden; }
.po-bar-fill { height: 100%; border-radius: 4px; }
.po-score-large { font-family: 'JetBrains Mono', monospace; font-size: 38px; font-weight: 700; color: #0F172A; }
.po-tau-track { position: relative; width: 100%; height: 8px; background-color: #E2E8F0; border-radius: 4px; margin: 10px 0 4px 0; }
.po-tau-fill { height: 100%; border-radius: 4px; }
.po-tau-marker { position: absolute; top: -4px; width: 2px; height: 16px; background-color: #0F172A; }
.po-verdict { padding: 8px 12px; border-radius: 8px; border-left: 4px solid; font-size: 13px; font-weight: 500; margin: 10px 0; }
.po-verdict-ok { background-color: #ECFDF5; border-left-color: #10B981; color: #065F46; }
.po-verdict-warn { background-color: #FFFBEB; border-left-color: #F59E0B; color: #92400E; }
</style>
"""

DEFAULT_SETTINGS = {
    "default_llm": "GPT", "temperature": 0.3, "top_p": 0.95, "max_tokens": 1024,
    "stop_sequences": "", "frequency_penalty": 0.0, "presence_penalty": 0.0,
    "tau": 75, "call_budget": 12, "target_score": 80,
    "fallback_order": ["GPT", "Gemini", "Claude", "Llama"],
    "per_run_token_cap": 4000, "monthly_spend_cap": 25.0, "hard_stop_budget": True,
    "persist_history": True, "redact_pii": True,
}

DEFAULT_PROFILE = {
    "display_name": "Alex Rivera", "initials": "AR", "email": "alex.rivera@promptopt.ai",
    "role": "ML Engineer", "plan": "Pro Research", "ui_theme": "Light",
    "default_category": "General", "timezone": "UTC",
    "notify_complete": True, "notify_budget": True, "two_fa": True,
}

NAV_ITEMS = [
    ("Dashboard", "Dashboard"),
    ("Optimization Run", "Optimization Run"),
    ("Compare", "Compare"),
    ("History", "History"),
    ("API Console", "API Console"),
]

SAMPLE_RECENT_RUNS = [
    "Explain quantum computing...",
    "Review Python function for bugs...",
    "Extract name, email, company...",
    "Summarize technical article...",
]


def init_session_state() -> None:
    if "settings" not in st.session_state:
        st.session_state["settings"] = dict(DEFAULT_SETTINGS)
    if "profile" not in st.session_state:
        st.session_state["profile"] = dict(DEFAULT_PROFILE)
    s, p = st.session_state["settings"], st.session_state["profile"]
    defaults = {
        "active_view": "Dashboard",
        "prompt": "", "target_llm": s["default_llm"], "task_category": p["default_category"],
        "examples": "", "tau": s["tau"], "call_budget": s["call_budget"], "target_score": s["target_score"],
        "analysis": None, "optimization": None, "original_generation": None,
        "optimized_generation": None, "evaluation": None,
        "recent_runs": list(SAMPLE_RECENT_RUNS),
        "api_keys": {k: os.environ.get(k, "") for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "GROQ_API_KEY")},
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def inject_ui() -> None:
    init_session_state()
    st.markdown(CSS, unsafe_allow_html=True)
    render_sidebar()


def render_sidebar() -> None:
    prof = st.session_state["profile"]
    active = st.session_state["active_view"]
    with st.sidebar:
        st.markdown('<div class="sb-header"><span class="sb-brand">✦ PromptOpt</span></div>', unsafe_allow_html=True)

        if st.button("+ New Optimization", key="nav_new_opt", use_container_width=True):
            st.session_state.update({"prompt": "", "examples": "", "analysis": None, "optimization": None, "active_view": "Dashboard"})
            st.rerun()

        for view_key, label in NAV_ITEMS:
            btn_type = "primary" if active == view_key else "secondary"
            if st.button(label, key=f"nav_{view_key}", type=btn_type, use_container_width=True):
                st.session_state["active_view"] = view_key
                st.rerun()

        st.markdown('<div class="sb-section-label">Recent Runs</div>', unsafe_allow_html=True)
        for idx, run_text in enumerate(st.session_state.get("recent_runs", [])[:4]):
            if st.button(run_text, key=f"recent_{idx}", use_container_width=True):
                st.session_state["prompt"] = run_text
                st.session_state["active_view"] = "Dashboard"
                st.rerun()

        st.markdown('<div class="sb-footer-sticky">', unsafe_allow_html=True)
        f1, f2 = st.columns([4, 1])
        with f1:
            if st.button(f"{prof['initials']} · {prof['display_name']}", key="nav_profile_footer", use_container_width=True):
                st.session_state["active_view"] = "Profile"
                st.rerun()
        with f2:
            if st.button("⚙️", key="nav_settings_footer", help="Application Settings", use_container_width=True):
                st.session_state["active_view"] = "Settings"
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


def render_header(title: str, subtitle: str = "Evaluate, refine, and benchmark LLM prompts with Bayesian search.") -> None:
    st.markdown(f'<div class="po-header"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def render_stepper(active_stage: int) -> None:
    stages = [(1, "Input, Analysis & Threshold"), (2, "Candidates, Bayesian Search & Generate"), (3, "Evaluate, Compare & Records")]
    parts = ['<div class="po-stepper">']
    for num, label in stages:
        cls = "po-step po-step-done" if num < active_stage else ("po-step po-step-active" if num == active_stage else "po-step")
        num_txt = "✓" if num < active_stage else str(num)
        parts.append(f'<div class="{cls}"><span class="po-step-num">{num_txt}</span><span>{label}</span></div>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)
