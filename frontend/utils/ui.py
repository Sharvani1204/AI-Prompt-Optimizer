import base64
import os
from pathlib import Path
from urllib.parse import quote
from typing import Optional
import streamlit as st

# Exact PromptOpt Color Palette
PALETTE = {
    "navy": "#142B4A",
    "navy_secondary": "#203F66",
    "accent_blue": "#356FA8",
    "bg_light_blue": "#F3F6FA",
    "bg_main": "#FFFFFF",
    "card_bg": "#FFFFFF",
    "text_primary": "#1D2939",
    "text_secondary": "#667085",
    "border": "#DCE3EC",
    "success": "#16865B",
    "warning": "#D99524",
    "error": "#D64545",
}

# Lucide SVG inner paths (24x24 viewBox)
LUCIDE_PATHS = {
    "layout-dashboard": (
        '<rect width="7" height="9" x="3" y="3" rx="1"/>'
        '<rect width="7" height="5" x="14" y="3" rx="1"/>'
        '<rect width="7" height="9" x="14" y="12" rx="1"/>'
        '<rect width="7" height="5" x="3" y="16" rx="1"/>'
    ),
    "wand-sparkles": (
        '<path d="m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.21 0 0 0 1.72 0L21.64 5.36a1.21 1.21 0 0 0 0-1.72"/>'
        '<path d="m14 7 3 3"/><path d="M5 6v4"/><path d="M19 14v4"/>'
        '<path d="M10 2v2"/><path d="M7 8H3"/><path d="M21 16h-4"/><path d="M11 3H9"/>'
    ),
    "workflow": (
        '<rect width="8" height="8" x="3" y="3" rx="2"/>'
        '<path d="M7 11v4a2 2 0 0 0 2 2h4"/>'
        '<rect width="8" height="8" x="13" y="13" rx="2"/>'
    ),
    "git-compare-arrows": (
        '<circle cx="5" cy="6" r="3"/>'
        '<path d="M12 6h5a2 2 0 0 1 2 2v7"/>'
        '<path d="m15 9-3-3 3-3"/>'
        '<circle cx="19" cy="18" r="3"/>'
        '<path d="M12 18H7a2 2 0 0 1-2-2V9"/>'
        '<path d="m9 15 3 3-3 3"/>'
    ),
    "library": (
        '<path d="m16 6 4 14"/>'
        '<path d="M12 6v14"/>'
        '<path d="M8 8v12"/>'
        '<path d="M4 4v16"/>'
    ),
    "history": (
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/>'
        '<path d="M12 7v5l4 2"/>'
    ),
    "terminal-square": (
        '<path d="m7 11 2-2-2-2"/>'
        '<path d="M11 13h4"/>'
        '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/>'
    ),
    "settings": (
        '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>'
        '<circle cx="12" cy="12" r="3"/>'
    ),
    "sparkles": (
        '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>'
    ),
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "bar-chart-3": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "chart-no-axes-combined": '<path d="M12 16v5"/><path d="M16 14v7"/><path d="M20 10v11"/><path d="m22 3-8.646 8.646a.5.5 0 0 1-.708 0L9.354 8.354a.5.5 0 0 0-.707 0L2 15"/><path d="M4 18v3"/><path d="M8 14v7"/>',
    "wallet": '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    "server": '<rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/>',
    "check-circle-2": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "shield-check": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "cpu": '<rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>',
    "log-out": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" x2="9" y1="12" y2="12"/>',
    "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
}

# Exact ordered navigation specification: (view_key, label, lucide_icon_name, key_slug)
NAV_ITEMS = [
    ("Dashboard", "Dashboard", "layout-dashboard", "nav_dashboard"),
    ("Optimization", "Optimization", "wand-sparkles", "nav_optimization"),
    ("Compare Models", "Compare Models", "git-compare-arrows", "nav_compare"),
    ("API Console", "API Console", "terminal-square", "nav_api_console"),
    ("History", "History", "history", "nav_history"),
    ("Prompt Templates", "Prompt Templates", "library", "nav_templates"),
    ("Settings", "Settings", "settings", "nav_settings"),
]


LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"


def _logo_base64() -> str:
    if LOGO_PATH.exists():
        return base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return ""


def promptopt_logo(size: int = 36) -> str:
    """Return the official PromptOpt logo image tag."""
    b64 = _logo_base64()
    if not b64:
        return ""
    return (
        f'<img src="data:image/png;base64,{b64}" width="{size}" height="{size}" '
        f'alt="PromptOpt Logo" style="border-radius:8px; object-fit:cover; display:block; flex-shrink:0;" />'
    )


PROMPTOPT_LOGO_DATA_URI = str(LOGO_PATH) if LOGO_PATH.exists() else "✦"


def lucide_icon(name: str, size: int = 18, color: str = "currentColor", stroke_width: float = 2.0) -> str:
    """Return an inline Lucide SVG element."""
    paths = LUCIDE_PATHS.get(name, LUCIDE_PATHS["sparkles"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0; vertical-align:middle;">'
        f"{paths}</svg>"
    )


def _icon_data_uri(name: str, color: str = "#FFFFFF") -> str:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{LUCIDE_PATHS[name]}</svg>'
    )
    return f'data:image/svg+xml,{quote(svg)}'


def _build_nav_icon_css() -> str:
    rules = []
    icon_targets = [(icon_name, key_slug) for _, _, icon_name, key_slug in NAV_ITEMS]
    icon_targets.append(("user", "sb_profile_btn"))
    icon_targets.append(("user", "sb_guest_profile_btn"))
    icon_targets.append(("log-out", "sb_signout_btn"))
    for icon_name, key_slug in icon_targets:
        uri = _icon_data_uri(icon_name, "#DCE7F5")
        uri_active = _icon_data_uri(icon_name, "#FFFFFF")
        rules.append(
            f"""
            section[data-testid="stSidebar"] .st-key-{key_slug} button {{
                display: flex !important;
                align-items: center !important;
                justify-content: flex-start !important;
                gap: 10px !important;
            }}
            section[data-testid="stSidebar"] .st-key-{key_slug} button::before {{
                content: "";
                display: inline-block;
                width: 16px;
                height: 16px;
                min-width: 16px;
                background-image: url("{uri}");
                background-repeat: no-repeat;
                background-size: 16px 16px;
                background-position: center;
                opacity: 0.92;
            }}
            section[data-testid="stSidebar"] .st-key-{key_slug} button[kind="primary"]::before,
            section[data-testid="stSidebar"] .st-key-{key_slug} button:hover::before {{
                background-image: url("{uri_active}");
                opacity: 1;
            }}
            """
        )
    return "\n".join(rules)


def _build_css() -> str:
    nav_icon_css = _build_nav_icon_css()
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    font-size: 15px;
    color: {PALETTE["text_primary"]};
}}

.stApp {{
    background-color: {PALETTE["bg_light_blue"]};
}}

.block-container {{
    padding-top: 3.25rem !important;
    padding-bottom: 2.25rem !important;
    max-width: 1280px;
}}

[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{
    font-size: 13px !important;
    color: {PALETTE["text_secondary"]} !important;
}}

#MainMenu, footer {{
    visibility: hidden;
    height: 0;
}}

header[data-testid="stHeader"] {{
    background-color: rgba(243, 246, 250, 0.85);
    backdrop-filter: blur(6px);
    border-bottom: 1px solid {PALETTE["border"]};
}}

.mono, code, pre, textarea {{
    font-family: 'JetBrains Mono', ui-monospace, 'Cascadia Code', Consolas, monospace !important;
}}

/* Sidebar: Fixed Dark Navy Theme */
section[data-testid="stSidebar"] {{
    background-color: {PALETTE["navy"]} !important;
    border-right: 1px solid {PALETTE["navy_secondary"]};
    min-width: 260px;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {{
    display: none !important;
    height: 0 !important;
    min-height: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
    display: flex !important;
    flex-direction: column !important;
    min-height: 100vh !important;
    padding-top: 0.75rem !important;
    padding-bottom: 0.85rem !important;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div {{
    display: flex !important;
    flex-direction: column !important;
    flex: 1 1 auto !important;
}}

section[data-testid="stSidebar"] > div:first-child {{
    padding-top: 0 !important;
    padding-bottom: 0 !important;
}}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label {{
    color: #FFFFFF;
}}

section[data-testid="stSidebar"] .stButton {{
    margin-bottom: 2px;
}}

section[data-testid="stSidebar"] button {{
    background-color: transparent !important;
    border: 1px solid transparent !important;
    color: #E6EEF8 !important;
    width: 100% !important;
    text-align: left !important;
    justify-content: flex-start !important;
    border-radius: 8px !important;
    padding: 0.42rem 0.8rem !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    min-height: 36px !important;
    transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}}

section[data-testid="stSidebar"] .st-key-sb_signin_nav_btn button {{
    background-color: #2B6CB0 !important;
    border-color: #2B6CB0 !important;
    color: #FFFFFF !important;
    justify-content: center !important;
    text-align: center !important;
    font-size: 13px !important;
    font-weight: 600 !important;
    min-height: 34px !important;
    padding: 0.35rem 0.5rem !important;
}}

section[data-testid="stSidebar"] .st-key-sb_signin_nav_btn button > div,
section[data-testid="stSidebar"] .st-key-sb_signup_nav_btn button > div {{
    justify-content: center !important;
    text-align: center !important;
}}

section[data-testid="stSidebar"] .st-key-sb_signup_nav_btn button {{
    background-color: rgba(255, 255, 255, 0.06) !important;
    border: 1px solid rgba(255, 255, 255, 0.22) !important;
    color: #E6EEF8 !important;
    justify-content: center !important;
    text-align: center !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    min-height: 34px !important;
    padding: 0.35rem 0.5rem !important;
}}

section[data-testid="stSidebar"] .st-key-sb_signup_nav_btn button:hover {{
    background-color: rgba(255, 255, 255, 0.12) !important;
    border-color: rgba(255, 255, 255, 0.35) !important;
}}

section[data-testid="stSidebar"] button > div {{
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    width: 100% !important;
}}

section[data-testid="stSidebar"] button p {{
    font-size: 15px !important;
    text-align: left !important;
    margin: 0 !important;
}}

section[data-testid="stSidebar"] button:hover {{
    background-color: {PALETTE["navy_secondary"]} !important;
    border-color: rgba(255, 255, 255, 0.08) !important;
    color: #FFFFFF !important;
}}

section[data-testid="stSidebar"] button[kind="primary"] {{
    background-color: {PALETTE["accent_blue"]} !important;
    border-color: rgba(255, 255, 255, 0.18) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 3px rgba(10, 22, 40, 0.25);
}}

section[data-testid="stSidebar"] button[kind="primary"]:hover {{
    background-color: #3D7BB8 !important;
}}

{nav_icon_css}

.sb-brand-card {{
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 4px 4px 12px 4px;
    margin-bottom: 0;
}}

.sb-header-divider {{
    height: 1px;
    background-color: rgba(255, 255, 255, 0.12);
    margin: 2px 0 12px 0;
}}

.sb-footer-anchor {{
    margin-top: auto !important;
    padding-top: 10px;
    border-top: 1px solid rgba(255, 255, 255, 0.1);
    width: 100%;
}}

section[data-testid="stSidebar"] .st-key-sb_collapse_btn button {{
    width: 32px !important;
    height: 32px !important;
    min-height: 32px !important;
    padding: 0 !important;
    justify-content: center !important;
    align-items: center !important;
    border-radius: 6px !important;
    color: #C7D6EA !important;
    margin-left: auto !important;
}}

section[data-testid="stSidebar"] .st-key-sb_collapse_btn button > div {{
    justify-content: center !important;
    width: auto !important;
}}

section[data-testid="stSidebar"] .st-key-sb_collapse_btn button:hover {{
    background-color: rgba(255, 255, 255, 0.1) !important;
    color: #FFFFFF !important;
}}

.sb-logo-mark {{
    width: 34px;
    height: 34px;
    border-radius: 8px;
    background-color: {PALETTE["accent_blue"]};
    display: flex;
    align-items: center;
    justify-content: center;
    border: 1px solid rgba(255, 255, 255, 0.2);
    flex-shrink: 0;
}}

.sb-brand-title {{
    font-size: 16px;
    font-weight: 700;
    color: #FFFFFF;
    letter-spacing: -0.02em;
    line-height: 1.2;
}}

.sb-brand-sub {{
    font-size: 11px;
    color: #B6C7DE;
    font-weight: 500;
}}

.sb-nav-label {{
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #8EA8C8;
    padding: 4px 10px 6px 10px;
}}

.sb-footer-note {{
    margin-top: 22px;
    padding: 10px 12px;
    border-radius: 8px;
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.09);
    font-size: 11.5px;
    color: #C7D6EA;
    line-height: 1.45;
}}

/* Main Content Buttons & Inputs */
button[kind="primary"] {{
    background-color: {PALETTE["navy"]} !important;
    border-color: {PALETTE["navy"]} !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    min-height: 40px !important;
}}

button[kind="primary"]:hover {{
    background-color: {PALETTE["navy_secondary"]} !important;
    border-color: {PALETTE["navy_secondary"]} !important;
}}

button[kind="secondary"] {{
    background-color: {PALETTE["card_bg"]} !important;
    border: 1px solid {PALETTE["border"]} !important;
    color: {PALETTE["text_primary"]} !important;
    font-weight: 500 !important;
    border-radius: 8px !important;
    min-height: 40px !important;
}}

button[kind="secondary"]:hover {{
    border-color: {PALETTE["accent_blue"]} !important;
    color: {PALETTE["navy"]} !important;
    background-color: #F8FAFD !important;
}}

div[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {PALETTE["card_bg"]};
    border: 1px solid {PALETTE["border"]} !important;
    border-radius: 10px !important;
    box-shadow: 0 1px 2px rgba(20, 43, 74, 0.04);
}}

textarea, input[type="text"], input[type="number"] {{
    border-color: {PALETTE["border"]} !important;
    border-radius: 8px !important;
    color: {PALETTE["text_primary"]} !important;
}}

[data-baseweb="input"] input[type="password"],
[data-baseweb="base-input"] input[type="password"] {{
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
    background: transparent !important;
}}

input[type="password"]::-ms-reveal,
input[type="password"]::-ms-clear {{
    display: none !important;
}}

[data-testid="InputInstructions"] {{
    display: none !important;
}}

textarea:focus, input[type="text"]:focus, input[type="number"]:focus {{
    border-color: {PALETTE["accent_blue"]} !important;
    box-shadow: 0 0 0 2px rgba(53, 111, 168, 0.18) !important;
}}

/* Page Headers & Hero */
.po-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    margin-bottom: 18px;
    padding-bottom: 14px;
    border-bottom: 1px solid {PALETTE["border"]};
}}

.po-header-title-row {{
    display: flex;
    align-items: center;
    gap: 10px;
}}

.po-header-icon {{
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background-color: #EAF0F8;
    border: 1px solid {PALETTE["border"]};
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: {PALETTE["navy"]};
}}

.po-header h1 {{
    font-size: 23px;
    font-weight: 700;
    color: {PALETTE["navy"]};
    margin: 0;
    letter-spacing: -0.02em;
}}

.po-header p {{
    font-size: 13.5px;
    color: {PALETTE["text_secondary"]};
    margin: 4px 0 0 0;
}}

.po-hero-banner {{
    background-color: {PALETTE["card_bg"]};
    border: 1px solid {PALETTE["border"]};
    border-left: 4px solid {PALETTE["navy"]};
    border-radius: 10px;
    padding: 20px 24px;
    margin-bottom: 18px;
    box-shadow: 0 1px 2px rgba(20, 43, 74, 0.04);
}}

.po-hero-banner h1 {{
    font-size: 24px;
    font-weight: 700;
    color: {PALETTE["navy"]};
    margin: 0 0 6px 0;
    letter-spacing: -0.02em;
}}

.po-hero-banner p {{
    font-size: 14px;
    color: {PALETTE["text_secondary"]};
    margin: 0;
}}

.po-project-subtitle {{
    font-size: 12px;
    color: {PALETTE["accent_blue"]};
    font-weight: 600;
    margin-bottom: 6px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}}

/* Cards & Stat Cards */
.po-card {{
    background-color: {PALETTE["card_bg"]};
    border: 1px solid {PALETTE["border"]};
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow: 0 1px 2px rgba(20, 43, 74, 0.04);
}}

.po-card-title {{
    font-size: 13px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: {PALETTE["text_secondary"]};
    margin-bottom: 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid #EEF2F6;
}}

.po-stat-card {{
    background-color: {PALETTE["card_bg"]};
    border: 1px solid {PALETTE["border"]};
    border-radius: 10px;
    padding: 16px 18px;
    min-height: 132px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 1px 2px rgba(20, 43, 74, 0.04);
}}

.po-stat-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
}}

.po-stat-label {{
    font-size: 13.5px;
    font-weight: 600;
    color: {PALETTE["text_secondary"]};
}}

.po-stat-value {{
    font-size: 24px;
    font-weight: 700;
    color: {PALETTE["navy"]};
    letter-spacing: -0.02em;
    margin: 8px 0 4px 0;
    line-height: 1.2;
}}

.po-stat-sub {{
    font-size: 13px;
    color: {PALETTE["text_secondary"]};
}}

.sb-status-pill {{
    margin-top: 18px;
    padding: 10px 12px;
    border-radius: 8px;
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.12);
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 500;
    color: #E6EEF8;
}}

.sb-dot {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}}

/* Stepper */
.po-stepper {{
    display: flex;
    gap: 10px;
    margin-bottom: 18px;
    padding: 10px 14px;
    background-color: {PALETTE["card_bg"]};
    border: 1px solid {PALETTE["border"]};
    border-radius: 10px;
}}

.po-step {{
    flex: 1;
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 12.5px;
    color: {PALETTE["text_secondary"]};
    padding: 6px 10px;
    border-radius: 8px;
    border: 1px solid transparent;
}}

.po-step-num {{
    width: 22px;
    height: 22px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 700;
    background-color: {PALETTE["bg_light_blue"]};
    color: {PALETTE["text_secondary"]};
    flex-shrink: 0;
}}

.po-step-active {{
    background-color: #EBF2FA;
    border-color: #C7DAEE;
    color: {PALETTE["navy"]};
    font-weight: 600;
}}

.po-step-active .po-step-num {{
    background-color: {PALETTE["navy"]};
    color: #FFFFFF;
}}

.po-step-done {{
    background-color: #ECF7F2;
    border-color: #BCE3D2;
    color: {PALETTE["success"]};
    font-weight: 500;
}}

.po-step-done .po-step-num {{
    background-color: {PALETTE["success"]};
    color: #FFFFFF;
}}

/* Pills / Badges */
.po-pill {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 999px;
    border: 1px solid {PALETTE["border"]};
    background-color: {PALETTE["bg_light_blue"]};
    color: {PALETTE["text_primary"]};
    margin-right: 6px;
}}

.po-pill-accent {{
    background-color: #EBF2FA;
    border-color: #BFD4EB;
    color: {PALETTE["navy"]};
}}

.po-pill-ok {{
    background-color: #ECF7F2;
    border-color: #B4E2CF;
    color: {PALETTE["success"]};
}}

.po-pill-warn {{
    background-color: #FDF6E9;
    border-color: #F2D8A7;
    color: #9C650D;
}}

.po-pill-error {{
    background-color: #FCEEEE;
    border-color: #F2BABA;
    color: {PALETTE["error"]};
}}

/* Metric Bars & Verdict */
.po-metric-row {{
    margin-bottom: 11px;
}}

.po-metric-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
    margin-bottom: 4px;
}}

.po-metric-label {{
    font-weight: 500;
    color: {PALETTE["text_primary"]};
}}

.po-metric-value {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    font-weight: 600;
}}

.po-bar-track {{
    width: 100%;
    height: 7px;
    background-color: #E8EEF5;
    border-radius: 4px;
    overflow: hidden;
}}

.po-bar-fill {{
    height: 100%;
    border-radius: 4px;
}}

.po-verdict {{
    padding: 10px 14px;
    border-radius: 8px;
    border-left: 4px solid;
    font-size: 13px;
    font-weight: 500;
    margin: 10px 0 14px 0;
}}

.po-verdict-ok {{
    background-color: #ECF7F2;
    border-left-color: {PALETTE["success"]};
    color: #115E40;
}}

.po-verdict-warn {{
    background-color: #FDF6E9;
    border-left-color: {PALETTE["warning"]};
    color: #8A580B;
}}

.po-verdict-error {{
    background-color: #FCEEEE;
    border-left-color: {PALETTE["error"]};
    color: #9E2C2C;
}}

.po-empty {{
    background-color: {PALETTE["card_bg"]};
    border: 1px dashed {PALETTE["border"]};
    border-radius: 10px;
    padding: 28px 22px;
    text-align: center;
    color: {PALETTE["text_secondary"]};
    margin: 10px 0;
}}

.po-empty h4 {{
    color: {PALETTE["navy"]};
    margin: 8px 0 4px 0;
    font-size: 15px;
    font-weight: 600;
}}

.po-empty p {{
    margin: 0;
    font-size: 13px;
}}

@media (max-width: 768px) {{
    .po-stepper {{ flex-direction: column; }}
    .po-header {{ flex-direction: column; }}
}}
/* Hide top Deploy bar & sidebar collapse button, keep sidebar & dashboard static */
header[data-testid="stHeader"],
.stAppDeployButton,
[data-testid="stToolbar"],
[data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"],
button[kind="headerNoPadding"] {{
    display: none !important;
}}
.block-container {{
    padding-top: 1.25rem !important;
}}
/* Clickable selectbox anywhere, no text cursor */
div[data-baseweb="select"] {{
    cursor: pointer !important;
}}
div[data-testid="stSelectbox"] input {{
    caret-color: transparent !important;
    user-select: none !important;
    cursor: pointer !important;
}}
</style>
"""


DEFAULT_SETTINGS = {
    "default_llm": "GPT",
    "default_category": "General",
    "quality_threshold": 70.0,
    "max_iterations": 10,
    "auto_analyze": True,
    "history_limit": 50,
    "api_base_url": os.environ.get("PROMPTOPT_API_URL", "http://localhost:8000"),
}


def init_session_state() -> None:
    if "settings" not in st.session_state:
        st.session_state["settings"] = dict(DEFAULT_SETTINGS)
    else:
        for k, v in DEFAULT_SETTINGS.items():
            st.session_state["settings"].setdefault(k, v)

    s = st.session_state["settings"]
    defaults = {
        "authenticated": False,
        "user": None,
        "auth_token": None,
        "active_view": "Dashboard",
        "prompt_name": "",
        "prompt": "",
        "target_llm": s["default_llm"],
        "task_category": s["default_category"],
        "examples": "",
        "include_examples": True,
        "quality_threshold": float(s["quality_threshold"]),
        "max_iterations": int(s["max_iterations"]),
        "analysis": None,
        "optimization": None,
        "session_runs": [],
        "selected_run_id": None,
        "selected_history_id": None,
        "comparison_results": [],
        "session_api_keys": {"openai": "", "gemini": "", "anthropic": "", "groq": ""},
        "original_generation": None,
        "optimized_generation": None,
        "evaluation": None,
        "api_keys": {
            k: os.environ.get(k, "")
            for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "GROQ_API_KEY")
        },
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def inject_ui() -> None:
    init_session_state()
    st.markdown(_build_css(), unsafe_allow_html=True)
    if st.session_state.get("active_view") == "Auth":
        st.markdown(
            "<style>section[data-testid='stSidebar'] { display: none !important; }</style>",
            unsafe_allow_html=True,
        )
    else:
        render_sidebar()


def render_sidebar() -> None:
    active = st.session_state.get("active_view", "Dashboard")
    collapsed = bool(st.session_state.get("sidebar_collapsed", False))
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"],
        section[data-testid="stSidebar"] > div:first-child,
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            overflow: hidden !important;
        }
        section[data-testid="stSidebar"] button,
        section[data-testid="stSidebar"] button p,
        section[data-testid="stSidebar"] .sb-brand-text,
        section[data-testid="stSidebar"] .sb-nav-label {
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: clip !important;
        }
        section[data-testid="stMain"],
        .main,
        [data-testid="stAppViewContainer"] > section.main {
            min-width: 0 !important;
            flex: 1 !important;
            overflow-x: hidden !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    if collapsed:
        st.markdown(
            """
            <style>
            section[data-testid="stSidebar"] {
                min-width: 72px !important;
                max-width: 72px !important;
                width: 72px !important;
                overflow: hidden !important;
                transition: width 0.18s ease;
            }
            section[data-testid="stSidebar"] > div:first-child,
            section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
                display: flex !important;
                flex-direction: column !important;
                align-items: center !important;
                padding-left: 0.45rem !important;
                padding-right: 0.45rem !important;
                overflow: hidden !important;
            }
            section[data-testid="stSidebar"] .sb-brand-text,
            section[data-testid="stSidebar"] .sb-nav-label,
            section[data-testid="stSidebar"] .sb-header-divider,
            section[data-testid="stSidebar"] button p {
                display: none !important;
                opacity: 0 !important;
                height: 0 !important;
                margin: 0 !important;
                padding: 0 !important;
            }
            section[data-testid="stSidebar"] .st-key-sb_collapse_btn button,
            section[data-testid="stSidebar"] .st-key-sb_collapse_btn button p {
                display: flex !important;
                visibility: visible !important;
                opacity: 1 !important;
                height: auto !important;
                align-items: center !important;
                justify-content: center !important;
                color: #FFFFFF !important;
                font-size: 16px !important;
                font-weight: 700 !important;
            }
            section[data-testid="stSidebar"] .st-key-sb_collapse_btn button:hover {
                background: rgba(255, 255, 255, 0.14) !important;
            }
            section[data-testid="stSidebar"] .sb-brand-card {
                justify-content: center !important;
                padding: 2px 0 8px 0 !important;
                margin: 0 auto 4px auto !important;
                width: 100% !important;
            }
            section[data-testid="stSidebar"] .st-key-sb_profile_btn button,
            section[data-testid="stSidebar"] .st-key-sb_signin_nav_btn button,
            section[data-testid="stSidebar"] .st-key-sb_collapse_btn button,
            section[data-testid="stSidebar"] .st-key-sb_signout_btn button {
                width: 44px !important;
                height: 38px !important;
                min-height: 38px !important;
                margin: 2px auto !important;
                padding: 0 !important;
                justify-content: center !important;
                gap: 0 !important;
            }
            section[data-testid="stSidebar"] .sb-footer-anchor {
                display: flex !important;
                flex-direction: column !important;
                align-items: center !important;
            }
            section[data-testid="stSidebar"] button {
                width: 44px !important;
                height: 42px !important;
                min-height: 42px !important;
                padding: 0 !important;
                margin: 0 auto !important;
                justify-content: center !important;
                align-items: center !important;
                gap: 0 !important;
            }
            section[data-testid="stSidebar"] button > div {
                width: auto !important;
                justify-content: center !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    with st.sidebar:
        brand_logo = promptopt_logo(36)
        if collapsed:
            st.markdown(
                f"""
                <div class="sb-brand-card">
                    {brand_logo}
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("»", key="sb_collapse_btn", help="Expand sidebar"):
                st.session_state["sidebar_collapsed"] = False
                st.rerun()
        else:
            hdr_left, hdr_right = st.columns([4.0, 1.0], vertical_alignment="center")
            with hdr_left:
                st.markdown(
                    f"""
                    <div class="sb-brand-card">
                        {brand_logo}
                        <div class="sb-brand-text">
                            <div class="sb-brand-title">PromptOpt</div>
                            <div class="sb-brand-sub">AI Prompt Workbench</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with hdr_right:
                if st.button("«", key="sb_collapse_btn", help="Collapse sidebar"):
                    st.session_state["sidebar_collapsed"] = True
                    st.rerun()
            st.markdown('<div class="sb-header-divider"></div>', unsafe_allow_html=True)

        if not collapsed:
            st.markdown('<div class="sb-nav-label">Workspace</div>', unsafe_allow_html=True)

        for idx, (view_key, label, _, key_slug) in enumerate(NAV_ITEMS):
            if idx == 3 and not collapsed:
                st.markdown('<div class="sb-nav-label" style="margin-top:8px;">Resources &amp; Tools</div>', unsafe_allow_html=True)
            btn_type = "primary" if active == view_key else "secondary"
            btn_label = "" if collapsed else label
            if st.button(btn_label, key=key_slug, type=btn_type, help=label, use_container_width=not collapsed):
                st.session_state["active_view"] = view_key
                st.rerun()

        st.markdown('<div class="sb-footer-anchor">', unsafe_allow_html=True)
        is_auth = bool(st.session_state.get("authenticated"))

        if is_auth:
            user_info = st.session_state.get("user") or {}
            profile_name = user_info.get("full_name") or "Profile"
            profile_label = "" if collapsed else f"Signed in as {profile_name}"
            profile_type = "primary" if active == "Profile" else "secondary"
            if st.button(profile_label, key="sb_profile_btn", type=profile_type, help=f"Profile ({profile_name})", use_container_width=not collapsed):
                st.session_state["active_view"] = "Profile"
                st.rerun()

            signout_label = "" if collapsed else "Sign Out"
            if st.button(signout_label, key="sb_signout_btn", help="Sign Out", use_container_width=not collapsed):
                import api_client
                token = st.session_state.get("auth_token")
                try:
                    api_client.logout_user(token)
                except Exception:
                    pass
                st.session_state["authenticated"] = False
                st.session_state["user"] = None
                st.session_state["auth_token"] = None
                st.session_state["_clear_auth_cookie"] = True
                st.session_state["revealed_api_keys"] = {}
                st.session_state["session_api_keys"] = {"openai": "", "gemini": "", "anthropic": "", "groq": ""}
                for k in (
                    "prompt_name", "prompt", "examples", "analysis", "optimization",
                    "session_runs", "history_rows", "cmp_prompt_scores", "api_console_last",
                    "original_generation", "optimized_generation", "evaluation",
                    "selected_run_id", "selected_history_id", "comparison_results",
                ):
                    st.session_state.pop(k, None)
                st.session_state["active_view"] = "Dashboard"
                st.rerun()
        else:
            if not collapsed:
                guest_type = "primary" if active == "Profile" else "secondary"
                if st.button("Guest Mode", key="sb_guest_profile_btn", type=guest_type, help="View Guest Profile", use_container_width=True):
                    st.session_state["active_view"] = "Profile"
                    st.rerun()
                g_c1, g_c2 = st.columns(2, gap="small")
                with g_c1:
                    if st.button("Sign In", key="sb_signin_nav_btn", type="primary", use_container_width=True):
                        st.session_state["auth_tab"] = "signin"
                        st.session_state["active_view"] = "Auth"
                        st.rerun()
                with g_c2:
                    if st.button("Create Account", key="sb_signup_nav_btn", use_container_width=True):
                        st.session_state["auth_tab"] = "signup"
                        st.session_state["active_view"] = "Auth"
                        st.rerun()
            else:
                if st.button("", key="sb_guest_profile_btn", help="Sign In / Guest Profile"):
                    st.session_state["active_view"] = "Profile"
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)


def render_header(title: str, subtitle: str, icon_name: Optional[str] = None) -> None:
    icon_html = (
        f'<div class="po-header-icon">{lucide_icon(icon_name, size=18, color=PALETTE["navy"])}</div>'
        if icon_name
        else ""
    )
    st.markdown(
        f"""
        <div class="po-header">
            <div>
                <div class="po-header-title-row">
                    {icon_html}
                    <h1>{title}</h1>
                </div>
                <p>{subtitle}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stepper(active_stage: int) -> None:
    stages = [
        (1, "Analyze Prompt & Detect Weaknesses", "7-dimension heuristic prompt analysis"),
        (2, "Hybrid Optimization", "LLM Rewriting, Candidate Generation, Bayesian Search & Refinement"),
        (3, "LLM Comparison & Evaluation", "Compare responses and evaluate quality"),
    ]
    parts = ['<div class="po-stepper">']
    for num, label, tip in stages:
        if num < active_stage:
            cls = "po-step po-step-done"
            num_txt = "✓"
        elif num == active_stage:
            cls = "po-step po-step-active"
            num_txt = str(num)
        else:
            cls = "po-step"
            num_txt = str(num)
        parts.append(
            f'<div class="{cls}" title="{tip}"><span class="po-step-num">{num_txt}</span><span>{label}</span></div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_stat_card(label: str, value: str, subtext: str, icon_name: str) -> None:
    icon_html = lucide_icon(icon_name, size=17, color=PALETTE["accent_blue"])
    st.markdown(
        f"""
        <div class="po-stat-card">
            <div class="po-stat-top">
                <span class="po-stat-label">{label}</span>
                {icon_html}
            </div>
            <div class="po-stat-value">{value}</div>
            <div class="po-stat-sub">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str, icon_name: str = "sparkles") -> None:
    icon_html = lucide_icon(icon_name, size=26, color=PALETTE["accent_blue"])
    st.markdown(
        f"""
        <div class="po-empty">
            {icon_html}
            <h4>{title}</h4>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
