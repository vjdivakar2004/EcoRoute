"""
EcoRoute design system
======================

One place for everything visual:

    inject_css()                 global stylesheet (call once in app.py)
    icon(name) / icon_uri(name)  inline SVG icons (no external files needed)
    page_header(...)             page title block used by every page
    section_title(...)           numbered / plain section headings
    kpi(...)                     KPI card (label, value, optional icon + hint)
    badge(...)                   small status pill
    empty_state(...)             friendly "nothing here yet" card
    pipeline(...)                horizontal workflow strip
    footer()                     page footer

To change the colour scheme of the whole website edit the CSS variables
in the ":root" block at the top of the stylesheet below.
"""

from urllib.parse import quote

import streamlit as st


# ----------------------------------------------------------------------
# ICONS  (Lucide-style line icons, stored as inner SVG markup)
# ----------------------------------------------------------------------
_ICON_PATHS = {
    "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "pin": '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "truck": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "route": '<circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/>',
    "map": '<path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/>',
    "leaf": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
    "chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "user-plus": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6"/><path d="M22 11h-6"/>',
    "sliders": '<path d="M21 4h-7M10 4H3M21 12h-9M8 12H3M21 20h-5M12 20H3M14 2v4M8 10v4M16 18v4"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "trend-down": '<path d="M22 17l-8.5-8.5-5 5L2 7"/><path d="M16 17h6v-6"/>',
    "rupee": '<path d="M6 3h12"/><path d="M6 8h12"/><path d="M6 13l8.5 8"/><path d="M6 13h3a4 4 0 0 0 0-8"/>',
    "fuel": '<path d="M3 22V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v17"/><path d="M3 22h12"/><path d="M15 11h2a2 2 0 0 1 2 2v3a2 2 0 0 0 4 0V8l-3-3"/><path d="M6 8h6"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M17 8l-5-5-5 5"/><path d="M12 3v12"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "inbox": '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
}


def icon(name, size=18, stroke=1.8, color="currentColor"):
    """Inline SVG icon as an HTML string."""
    inner = _ICON_PATHS.get(name, _ICON_PATHS["dashboard"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" '
        f'height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{inner}</svg>'
    )


def icon_uri(name, color="#ffffff"):
    """Icon as a data-URI, for use inside CSS (mask-image / background)."""
    return "data:image/svg+xml;utf8," + quote(icon(name, 24, 1.8, color), safe="")


def _html(markup):
    """Collapse multi-line HTML so Markdown never treats it as a code block."""
    return "".join(line.strip() for line in markup.strip().splitlines())


# ----------------------------------------------------------------------
# GLOBAL STYLESHEET
# ----------------------------------------------------------------------
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* =====================================================================
   1. DESIGN TOKENS  - change these to re-theme the whole website
   ===================================================================== */
:root {
    --brand-50:  #ecfdf5;
    --brand-100: #d1fae5;
    --brand-500: #10b981;
    --brand-600: #059669;
    --brand-700: #047857;

    --ink-900: #0f172a;
    --ink-800: #1e293b;
    --ink-700: #334155;
    --ink-500: #64748b;
    --ink-400: #94a3b8;
    --ink-300: #cbd5e1;
    --ink-200: #e2e8f0;
    --ink-100: #f1f5f9;
    --ink-50:  #f8fafc;

    --page-bg: #f4f6f9;
    --card-bg: #ffffff;
    --radius: 12px;
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, .05);
    --shadow-md: 0 4px 14px rgba(15, 23, 42, .07);
    --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

/* =====================================================================
   2. BASE
   ===================================================================== */
html, body, .stApp {
    font-family: var(--font);
    color: var(--ink-900);
    -webkit-font-smoothing: antialiased;
}
.stApp { background: var(--page-bg); }

/* Hide Streamlit chrome so it looks like a real website */
#MainMenu, footer,
[data-testid="stMainMenu"],
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
[data-testid="stDeployButton"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
/* Never hide the button that re-opens a collapsed sidebar */
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] { display: flex !important; visibility: visible !important; }

/* Hide the automatic "pages/" file list Streamlit adds to the sidebar */
[data-testid="stSidebarNav"] { display: none !important; }

.main .block-container, [data-testid="stMainBlockContainer"] {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1320px;
}

h1, h2, h3, h4 {
    font-family: var(--font);
    color: var(--ink-900) !important;
    letter-spacing: -0.01em;
}
h3 {
    font-size: 1.08rem !important;
    font-weight: 650 !important;
    margin: 1.7rem 0 .6rem !important;
    padding: 0 !important;
}
h4 { font-size: .98rem !important; font-weight: 650 !important; }
p, li, label { font-family: var(--font); }
[data-testid="stCaptionContainer"] { color: var(--ink-500); }
hr { border-color: var(--ink-200) !important; margin: 1.5rem 0 !important; }

/* =====================================================================
   3. SIDEBAR
   ===================================================================== */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    background: var(--ink-900) !important;
    border-right: 1px solid #1e293b;
}
section[data-testid="stSidebar"] .block-container,
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 1.4rem; }

section[data-testid="stSidebar"] :is(p, span, label, div, small, li) { color: #cbd5e1; }
section[data-testid="stSidebar"] hr { border-color: #1e293b !important; margin: 1rem 0 !important; }
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #7d8ea5; }

/* brand */
.sb-brand { display: flex; align-items: center; gap: 11px; margin-bottom: 1.2rem; }
.sb-logo {
    width: 38px; height: 38px; border-radius: 10px; flex: none;
    background: linear-gradient(135deg, #10b981, #047857);
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 4px 12px rgba(16, 185, 129, .35);
}
.sb-logo svg { stroke: #fff !important; }
.sb-name { font-size: 19px; font-weight: 750; color: #fff !important; letter-spacing: -.02em; line-height: 1.1; }
.sb-tag  { font-size: 11px; color: #7d8ea5 !important; margin-top: 2px; }

/* user chip */
.sb-user {
    display: flex; align-items: center; gap: 10px;
    background: rgba(255, 255, 255, .045);
    border: 1px solid rgba(255, 255, 255, .07);
    border-radius: 10px; padding: 10px 12px; margin-bottom: 1.1rem;
}
.sb-avatar {
    width: 34px; height: 34px; border-radius: 50%; flex: none;
    background: var(--brand-600); color: #fff !important;
    display: flex; align-items: center; justify-content: center;
    font-size: 13px; font-weight: 700;
}
.sb-uname { font-size: 13px; font-weight: 600; color: #f1f5f9 !important; line-height: 1.25; }
.sb-urole { font-size: 10.5px; font-weight: 600; letter-spacing: .06em; color: #34d399 !important; }

.sidebar-section-title {
    font-size: 10.5px; font-weight: 700; letter-spacing: .12em;
    color: #64748b !important; margin: .4rem 0 .5rem .4rem;
}

/* navigation (st.radio restyled as a menu) */
section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] { gap: 2px !important; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    display: flex; align-items: center;
    padding: 9px 12px !important; margin: 0 !important;
    border-radius: 8px !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    cursor: pointer; transition: background .15s ease;
    width: 100%; box-sizing: border-box;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background: rgba(255, 255, 255, .06) !important; }
/* hide the round radio dot (never the text container) */
section[data-testid="stSidebar"] [data-testid="stRadio"] label > div:first-child:not([data-testid="stMarkdownContainer"]) { display: none !important; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label p { font-size: 14px; font-weight: 500; color: #cbd5e1; margin: 0; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label::before {
    content: ""; flex: none; width: 18px; height: 18px; margin-right: 11px;
    background-color: #7d8ea5;
    -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
    -webkit-mask-position: center; mask-position: center;
    -webkit-mask-size: contain; mask-size: contain;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: rgba(16, 185, 129, .14) !important;
    border-color: rgba(16, 185, 129, .25) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p { color: #fff; font-weight: 650; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked)::before { background-color: #34d399; }

/* sign-out button */
section[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: 1px solid #334155 !important;
    color: #e2e8f0 !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    min-height: 40px;
}
section[data-testid="stSidebar"] .stButton > button p { color: #e2e8f0 !important; }
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(239, 68, 68, .14) !important;
    border-color: rgba(239, 68, 68, .5) !important;
}
section[data-testid="stSidebar"] [data-testid="stAlert"] {
    background: rgba(245, 158, 11, .12) !important;
    border: 1px solid rgba(245, 158, 11, .3) !important;
}
section[data-testid="stSidebar"] [data-testid="stAlert"] * { color: #fcd34d !important; font-size: 12.5px; }

/* =====================================================================
   4. PAGE HEADER + SECTION TITLES
   ===================================================================== */
.pg-head { margin-bottom: 1.4rem; padding-bottom: 1.1rem; border-bottom: 1px solid var(--ink-200); }
.eyebrow {
    font-size: 11.5px; font-weight: 700; letter-spacing: .12em;
    color: var(--brand-600); margin-bottom: 6px; text-transform: uppercase;
}
.hero {
    font-size: 28px; font-weight: 750; letter-spacing: -.025em;
    line-height: 1.15; color: var(--ink-900);
}
.pg-sub { font-size: 14.5px; color: var(--ink-500); margin-top: 7px; max-width: 760px; line-height: 1.55; }

.sec { display: flex; align-items: center; gap: 12px; margin: 1.9rem 0 .75rem; }
.sec-step {
    width: 26px; height: 26px; border-radius: 50%; flex: none;
    background: var(--brand-600); color: #fff;
    font-size: 12.5px; font-weight: 700;
    display: flex; align-items: center; justify-content: center;
}
.sec-title { font-size: 16px; font-weight: 650; color: var(--ink-900); letter-spacing: -.01em; }
.sec-sub { font-size: 13px; color: var(--ink-500); margin-top: 1px; }

/* =====================================================================
   5. CARDS
   ===================================================================== */
.kpi {
    background: var(--card-bg);
    border: 1px solid var(--ink-200);
    border-radius: var(--radius);
    padding: 18px 20px;
    box-shadow: var(--shadow-sm);
    display: flex; align-items: flex-start; justify-content: space-between; gap: 12px;
    min-height: 100px;
    transition: box-shadow .15s ease, border-color .15s ease;
}
.kpi:hover { box-shadow: var(--shadow-md); border-color: var(--ink-300); }
.kpi-label { font-size: 12.5px; font-weight: 550; color: var(--ink-500); }
.kpi-value { font-size: 28px; font-weight: 750; color: var(--ink-900); letter-spacing: -.025em; margin-top: 6px; line-height: 1.1; }
.kpi-hint  { font-size: 12px; color: var(--ink-500); margin-top: 6px; }
.kpi-icon {
    width: 40px; height: 40px; border-radius: 10px; flex: none;
    display: flex; align-items: center; justify-content: center;
    background: var(--brand-50); color: var(--brand-600);
}
.kpi-icon.blue  { background: #eff6ff; color: #2563eb; }
.kpi-icon.amber { background: #fffbeb; color: #d97706; }
.kpi-icon.slate { background: var(--ink-100); color: var(--ink-700); }

.section-card, .admin-card {
    background: var(--card-bg); border: 1px solid var(--ink-200);
    border-radius: var(--radius); padding: 20px 22px;
    box-shadow: var(--shadow-sm); margin: 8px 0 18px;
}

/* native st.metric -> card */
[data-testid="stMetric"] {
    background: var(--card-bg); border: 1px solid var(--ink-200);
    border-radius: var(--radius); padding: 14px 18px;
    box-shadow: var(--shadow-sm);
}
[data-testid="stMetricLabel"] p { font-size: 12.5px !important; font-weight: 550 !important; color: var(--ink-500) !important; }
[data-testid="stMetricValue"] { font-size: 24px !important; font-weight: 700 !important; color: var(--ink-900) !important; letter-spacing: -.02em; }
[data-testid="stMetricDelta"] { font-size: 12.5px !important; font-weight: 600 !important; }

div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: var(--radius); }

.empty {
    background: var(--card-bg); border: 1px dashed var(--ink-300);
    border-radius: var(--radius); padding: 44px 24px; text-align: center;
}
.empty-ico {
    width: 52px; height: 52px; border-radius: 14px; margin: 0 auto 14px;
    background: var(--brand-50); color: var(--brand-600);
    display: flex; align-items: center; justify-content: center;
}
.empty-title { font-size: 16px; font-weight: 650; color: var(--ink-900); }
.empty-text  { font-size: 13.5px; color: var(--ink-500); margin-top: 5px; max-width: 460px; margin-left: auto; margin-right: auto; line-height: 1.55; }

/* workflow strip */
.flow { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 6px 0 4px; }
.flow-step {
    background: var(--card-bg); border: 1px solid var(--ink-200);
    border-radius: var(--radius); padding: 16px 16px 15px; position: relative;
    box-shadow: var(--shadow-sm);
}
.flow-no  { font-size: 11px; font-weight: 700; letter-spacing: .1em; color: var(--brand-600); }
.flow-ttl { font-size: 14.5px; font-weight: 650; margin-top: 5px; color: var(--ink-900); }
.flow-txt { font-size: 12.5px; color: var(--ink-500); margin-top: 4px; line-height: 1.5; }
@media (max-width: 900px) { .flow { grid-template-columns: repeat(2, 1fr); } }

/* =====================================================================
   6. BUTTONS
   ===================================================================== */
div.stButton > button,
div.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    border-radius: 9px !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    min-height: 42px;
    border: 1px solid var(--ink-300) !important;
    background: #fff;
    color: var(--ink-800);
    box-shadow: var(--shadow-sm);
    transition: all .15s ease !important;
}
div.stButton > button:hover,
div.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    border-color: var(--brand-600) !important;
    color: var(--brand-700);
    box-shadow: var(--shadow-md);
}
div.stButton > button[kind="primary"],
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
    background: var(--brand-600) !important;
    border: 1px solid var(--brand-600) !important;
    color: #fff !important;
}
div.stButton > button[kind="primary"]:hover,
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background: var(--brand-700) !important;
    border-color: var(--brand-700) !important;
    color: #fff !important;
}
div.stButton > button[kind="primary"] p,
[data-testid="stBaseButton-primary"] p,
[data-testid="stBaseButton-primaryFormSubmit"] p { color: #fff !important; }

/* =====================================================================
   7. FORM CONTROLS
   ===================================================================== */
[data-testid="stWidgetLabel"] p { font-size: 13px !important; font-weight: 600 !important; color: var(--ink-700) !important; }
div[data-baseweb="input"], div[data-baseweb="base-input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {
    border-radius: 9px !important;
}
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {
    background: #fff !important;
    border-color: var(--ink-300) !important;
}
div[data-baseweb="input"]:focus-within, div[data-baseweb="select"] > div:focus-within, div[data-baseweb="textarea"]:focus-within {
    border-color: var(--brand-600) !important;
    box-shadow: 0 0 0 3px rgba(5, 150, 105, .15) !important;
}
[data-testid="stFileUploaderDropzone"] {
    background: #fff; border: 1.5px dashed var(--ink-300); border-radius: var(--radius);
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--brand-600); background: var(--brand-50); }

[data-testid="stForm"] {
    background: var(--card-bg); border: 1px solid var(--ink-200) !important;
    border-radius: 14px; padding: 26px 26px 18px; box-shadow: var(--shadow-md);
}

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--ink-200); }
.stTabs [data-baseweb="tab"] { padding: 10px 16px; font-weight: 600; color: var(--ink-500); }
.stTabs [aria-selected="true"] { color: var(--brand-700); }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--brand-600); }

/* alerts, tables, expanders */
div[data-testid="stAlert"] { border-radius: 10px !important; border: 1px solid rgba(15, 23, 42, .06); }
div[data-testid="stDataFrame"] {
    border: 1px solid var(--ink-200); border-radius: var(--radius);
    overflow: hidden; box-shadow: var(--shadow-sm);
}
[data-testid="stExpander"] { border: 1px solid var(--ink-200) !important; border-radius: var(--radius) !important; background: #fff; }

/* =====================================================================
   8. BADGES
   ===================================================================== */
.badge { display: inline-block; border-radius: 999px; padding: 3px 10px; font-size: 11.5px; font-weight: 650; }
.badge-green { background: #dcfce7; color: #166534; }
.badge-blue  { background: #dbeafe; color: #1e40af; }
.badge-amber { background: #fef3c7; color: #92400e; }
.badge-red   { background: #fee2e2; color: #991b1b; }
.badge-slate { background: var(--ink-100); color: var(--ink-700); }

/* =====================================================================
   9. LOGIN / REQUEST-ACCESS
   ===================================================================== */
.auth-panel {
    background:
        radial-gradient(circle at 85% 0%, rgba(52, 211, 153, .30), transparent 45%),
        linear-gradient(160deg, #0f172a 0%, #0b3b2e 100%);
    border-radius: 18px; padding: 44px 40px; min-height: 560px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: var(--shadow-md);
}
.auth-panel, .auth-panel * { color: #e2e8f0; }
.auth-brand { display: flex; align-items: center; gap: 12px; }
.auth-brand .sb-name { font-size: 22px; }
.auth-headline { font-size: 32px; font-weight: 750; letter-spacing: -.03em; line-height: 1.15; color: #fff !important; margin: 38px 0 12px; }
.auth-lead { font-size: 15px; line-height: 1.6; color: #a7c4b8 !important; max-width: 440px; }
.auth-feats { margin-top: 30px; display: flex; flex-direction: column; gap: 16px; }
.auth-feat { display: flex; gap: 13px; align-items: flex-start; }
.auth-feat-ico {
    width: 34px; height: 34px; border-radius: 9px; flex: none;
    background: rgba(255, 255, 255, .08); border: 1px solid rgba(255, 255, 255, .1);
    display: flex; align-items: center; justify-content: center; color: #34d399 !important;
}
.auth-feat-ico svg { stroke: #34d399 !important; }
.auth-feat-t { font-size: 14px; font-weight: 650; color: #fff !important; }
.auth-feat-d { font-size: 12.5px; color: #94b5a6 !important; margin-top: 2px; line-height: 1.5; }
.auth-foot { font-size: 12px; color: #6f8f80 !important; margin-top: 30px; }

.auth-form-head { margin: 10px 0 18px; }
.auth-form-title { font-size: 26px; font-weight: 750; letter-spacing: -.025em; color: var(--ink-900); }
.auth-form-sub { font-size: 14px; color: var(--ink-500); margin-top: 6px; line-height: 1.55; }
.auth-or { text-align: center; color: var(--ink-500); font-size: 13px; margin: 18px 0 10px; }

/* =====================================================================
   10. DELIVERY TIMELINE (map page)
   ===================================================================== */
.legend { display: flex; flex-wrap: wrap; gap: 10px; }
.legend-item {
    display: inline-flex; align-items: center; gap: 8px;
    background: #fff; border: 1px solid var(--ink-200); border-radius: 999px;
    padding: 6px 14px; font-size: 12.5px; font-weight: 600; color: var(--ink-700);
}
.legend-dot { width: 10px; height: 10px; border-radius: 50%; }
.legend-line { width: 22px; height: 0; border-top: 3px solid; }

.tl { position: relative; margin: 6px 0 10px; }
.tl-item { display: flex; gap: 16px; position: relative; padding-bottom: 14px; }
.tl-item:not(:last-child)::before {
    content: ""; position: absolute; left: 17px; top: 38px; bottom: -2px;
    width: 2px; background: var(--ink-200);
}
.tl-dot {
    width: 36px; height: 36px; border-radius: 50%; flex: none; z-index: 1;
    color: #fff; font-weight: 700; font-size: 14px;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 0 0 4px var(--page-bg);
}
.tl-card {
    flex: 1; background: #fff; border: 1px solid var(--ink-200);
    border-radius: var(--radius); padding: 12px 16px; box-shadow: var(--shadow-sm);
}
.tl-tag  { font-size: 10.5px; font-weight: 700; letter-spacing: .1em; }
.tl-name { font-size: 15px; font-weight: 650; color: var(--ink-900); margin-top: 2px; }
.tl-meta { font-size: 12.5px; color: var(--ink-500); margin-top: 3px; line-height: 1.5; }

/* =====================================================================
   11. FOOTER + SCROLLBAR
   ===================================================================== */
.app-footer {
    margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--ink-200);
    display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
    font-size: 12px; color: var(--ink-500);
}
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: var(--ink-300); border-radius: 10px; }
::-webkit-scrollbar-track { background: transparent; }
</style>
"""


def inject_css():
    """Inject the global stylesheet. Call once, near the top of app.py."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------
# COMPONENTS
# ----------------------------------------------------------------------
def page_header(eyebrow, title, subtitle=None):
    """Standard title block shown at the top of every page."""
    sub = f'<div class="pg-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        _html(
            f'<div class="pg-head"><div class="eyebrow">{eyebrow}</div>'
            f'<div class="hero">{title}</div>{sub}</div>'
        ),
        unsafe_allow_html=True,
    )


def section_title(title, sub=None, step=None):
    """Section heading. Pass step=1,2,3... for a numbered step badge."""
    badge_html = f'<div class="sec-step">{step}</div>' if step else ""
    sub_html = f'<div class="sec-sub">{sub}</div>' if sub else ""
    st.markdown(
        _html(
            f'<div class="sec">{badge_html}<div>'
            f'<div class="sec-title">{title}</div>{sub_html}</div></div>'
        ),
        unsafe_allow_html=True,
    )


def kpi(label, value, icon_name=None, hint=None, tone=""):
    """
    KPI card.  kpi("Datasets", 4)  still works; the extra arguments are
    optional:  icon_name (see _ICON_PATHS), hint (small text), and
    tone ("", "blue", "amber", "slate") for the icon colour.
    """
    icon_html = (
        f'<div class="kpi-icon {tone}">{icon(icon_name, 20)}</div>'
        if icon_name else ""
    )
    hint_html = f'<div class="kpi-hint">{hint}</div>' if hint else ""
    st.markdown(
        _html(
            f'<div class="kpi"><div>'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div>{hint_html}</div>'
            f'{icon_html}</div>'
        ),
        unsafe_allow_html=True,
    )


def badge(text, tone="green"):
    """Return badge HTML (use inside st.markdown(..., unsafe_allow_html=True))."""
    return f'<span class="badge badge-{tone}">{text}</span>'


def empty_state(title, message, icon_name="route"):
    st.markdown(
        _html(
            f'<div class="empty"><div class="empty-ico">{icon(icon_name, 26)}</div>'
            f'<div class="empty-title">{title}</div>'
            f'<div class="empty-text">{message}</div></div>'
        ),
        unsafe_allow_html=True,
    )


def pipeline(steps):
    """steps = [(title, description), ...]  ->  numbered workflow strip."""
    cells = "".join(
        f'<div class="flow-step"><div class="flow-no">STEP {i}</div>'
        f'<div class="flow-ttl">{t}</div><div class="flow-txt">{d}</div></div>'
        for i, (t, d) in enumerate(steps, 1)
    )
    st.markdown(_html(f'<div class="flow">{cells}</div>'), unsafe_allow_html=True)


def footer():
    st.markdown(
        _html(
            '<div class="app-footer">'
            '<span>EcoRoute &middot; AI-powered route optimization for sustainable delivery</span>'
            '<span>Map data &copy; OpenStreetMap contributors</span></div>'
        ),
        unsafe_allow_html=True,
    )
