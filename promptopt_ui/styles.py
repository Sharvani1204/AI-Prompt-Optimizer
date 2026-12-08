import streamlit as st

CSS = """
<style>
html, body, [class*="css"] {
    font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: #1A1F2B;
}

/* Subtle architectural dot-grid background */
.stApp {
    background-color: #F5F4EF;
    background-image: radial-gradient(#D8D5CA 1px, transparent 1px);
    background-size: 20px 20px;
}

/* Sidebar polish */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E3E1D8;
}

.mono, code, pre, textarea {
    font-family: 'JetBrains Mono', ui-monospace, 'Cascadia Code', Consolas, monospace !important;
}

/* Primary button */
button[kind="primary"] {
    background-color: #2352D8 !important;
    border-color: #2352D8 !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    border-radius: 6px !important;
}
button[kind="primary"]:hover {
    background-color: #1B41B0 !important;
    border-color: #1B41B0 !important;
}

/* Cards */
.po-card {
    background-color: #FFFFFF;
    border: 1px solid #E3E1D8;
    border-radius: 10px;
    padding: 18px 22px;
    margin-bottom: 16px;
    box-shadow: 0 1px 3px rgba(26, 31, 43, 0.05);
}

.po-card-title {
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #626B7B;
    margin-bottom: 12px;
    border-bottom: 1px solid #F0EEE8;
    padding-bottom: 6px;
}

/* Pills */
.po-pill {
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 4px;
    border: 1px solid #E3E1D8;
    background-color: #F5F4EF;
    color: #1A1F2B;
}

.po-pill-ok {
    background-color: #E8F3F1;
    border-color: #0B6B5F;
    color: #0B6B5F;
}

.po-pill-warn {
    background-color: #FDF2E9;
    border-color: #9A4605;
    color: #9A4605;
}

.po-pill-accent {
    background-color: #EEF2FC;
    border-color: #2352D8;
    color: #2352D8;
}

/* Metric Bars */
.po-metric-row {
    margin-bottom: 12px;
}

.po-metric-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
    margin-bottom: 5px;
}

.po-metric-label {
    font-weight: 500;
    color: #1A1F2B;
}

.po-metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    font-weight: 600;
}

.po-bar-track {
    width: 100%;
    height: 7px;
    background-color: #ECEAE2;
    border-radius: 4px;
    overflow: hidden;
}

.po-bar-fill {
    height: 100%;
    border-radius: 4px;
}

/* Score & Tau Marker */
.po-score-large {
    font-family: 'JetBrains Mono', monospace;
    font-size: 44px;
    font-weight: 700;
    line-height: 1.1;
    color: #1A1F2B;
}

.po-tau-track {
    position: relative;
    width: 100%;
    height: 10px;
    background-color: #ECEAE2;
    border-radius: 5px;
    margin: 14px 0 6px 0;
}

.po-tau-fill {
    height: 100%;
    border-radius: 5px;
}

.po-tau-marker {
    position: absolute;
    top: -4px;
    width: 2px;
    height: 18px;
    background-color: #1A1F2B;
}

/* Verdict Banner */
.po-verdict {
    padding: 12px 16px;
    border-radius: 8px;
    border-left: 4px solid;
    font-size: 13px;
    font-weight: 500;
    margin: 12px 0;
    box-shadow: 0 1px 2px rgba(26, 31, 43, 0.04);
}

.po-verdict-ok {
    background-color: #E8F3F1;
    border-left-color: #0B6B5F;
    color: #0B6B5F;
}

.po-verdict-warn {
    background-color: #FDF2E9;
    border-left-color: #9A4605;
    color: #9A4605;
}

/* Pipeline Stepper */
.po-stepper {
    display: flex;
    gap: 10px;
    margin-bottom: 22px;
    padding: 12px 16px;
    background-color: #FFFFFF;
    border: 1px solid #E3E1D8;
    border-radius: 10px;
    box-shadow: 0 1px 3px rgba(26, 31, 43, 0.05);
}

.po-step {
    flex: 1;
    font-size: 12px;
    font-weight: 500;
    color: #626B7B;
    padding: 8px 12px;
    border-radius: 6px;
    border: 1px solid transparent;
    text-align: center;
}

.po-step-active {
    color: #2352D8;
    background-color: #EEF2FC;
    border-color: #2352D8;
    font-weight: 600;
}

.po-step-done {
    color: #0B6B5F;
    background-color: #E8F3F1;
    border-color: #0B6B5F;
}
</style>
"""


def inject_styles() -> None:
    """Inject the single consolidated CSS block for PromptOpt UI."""
    st.markdown(CSS, unsafe_allow_html=True)
