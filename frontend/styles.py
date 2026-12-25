"""Centralized high-contrast CSS styles and reusable HTML hero/card helpers."""

import html
import streamlit as st

PORTAL_CSS = """
<style>
:root {
    color-scheme: light;
    --bg-page: #f4f8f5;
    --bg-surface: #ffffff;
    --bg-muted: #e8f1eb;
    --border-subtle: #c5d6cb;
    --border-input: #7c9686;
    --text-primary: #111827;
    --text-secondary: #1f2937;
    --text-muted: #374151;
    --brand-green: #1b5e38;
    --brand-green-hover: #14472a;
    --text-on-dark: #f9fafb;
    --link-color: #14532d;
}

html, body, [class*="css"] {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color-scheme: light;
}

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background: var(--bg-page) !important;
    color: var(--text-primary) !important;
}

.block-container {
    max-width: 1180px;
    padding-top: 1.25rem;
    padding-bottom: 2.5rem;
}

#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stHeader"] {
    background: transparent !important;
}

/* Global typography — never allow faded dark-on-dark or white-on-white */
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
.stApp [data-testid="stHeading"] *,
.stApp [data-testid="stMarkdownContainer"] h1,
.stApp [data-testid="stMarkdownContainer"] h2,
.stApp [data-testid="stMarkdownContainer"] h3,
.stApp [data-testid="stMarkdownContainer"] h4 {
    color: #0f3d23 !important;
}

.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li,
.stApp [data-testid="stMarkdownContainer"] strong,
.stApp [data-testid="stMarkdownContainer"] span,
.stApp [data-testid="stText"] {
    color: var(--text-primary) !important;
}

.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] p,
.stApp [data-testid="stCaptionContainer"] span,
.stApp small {
    color: var(--text-muted) !important;
    opacity: 1 !important;
    font-size: 0.9rem !important;
}

.stApp [data-testid="stMarkdownContainer"] a {
    color: var(--link-color) !important;
    font-weight: 600;
    text-decoration: underline;
}

.stApp [data-testid="stMarkdownContainer"] a:hover {
    color: #0b3d1f !important;
}

.stApp hr {
    border-color: var(--border-subtle) !important;
    margin: 1.1rem 0 !important;
}

/* Labels for all widgets */
.stApp label,
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stWidgetLabel"] span,
.stApp [data-testid="stTextInput"] label,
.stApp [data-testid="stTextArea"] label,
.stApp [data-testid="stNumberInput"] label,
.stApp [data-testid="stSelectbox"] label {
    color: var(--text-primary) !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    opacity: 1 !important;
}

/* Text inputs, text areas, number inputs — strict dark text on white background */
.stApp input,
.stApp textarea,
.stApp [data-baseweb="input"],
.stApp [data-baseweb="base-input"],
.stApp [data-baseweb="textarea"] {
    background-color: #ffffff !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    caret-color: #111827 !important;
}

.stApp [data-baseweb="input"],
.stApp [data-baseweb="textarea"] {
    border: 1.5px solid var(--border-input) !important;
    border-radius: 10px !important;
}

.stApp [data-baseweb="input"]:focus-within,
.stApp [data-baseweb="textarea"]:focus-within {
    border-color: var(--brand-green) !important;
    box-shadow: 0 0 0 2px rgba(27, 94, 56, 0.2) !important;
}

.stApp input::placeholder,
.stApp textarea::placeholder {
    color: #4b5563 !important;
    -webkit-text-fill-color: #4b5563 !important;
    opacity: 1 !important;
}

/* Number input stepper buttons */
.stApp [data-testid="stNumberInput"] button {
    background-color: #e8f1eb !important;
    color: #111827 !important;
    border: 1px solid var(--border-subtle) !important;
}

.stApp [data-testid="stNumberInput"] button:hover {
    background-color: #d2e4d8 !important;
    color: #0f3d23 !important;
}

.stApp [data-testid="stNumberInput"] button svg {
    fill: #111827 !important;
    color: #111827 !important;
}

/* Selectbox control */
.stApp [data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #111827 !important;
    border: 1.5px solid var(--border-input) !important;
    border-radius: 10px !important;
}

.stApp [data-baseweb="select"] span,
.stApp [data-baseweb="select"] div,
.stApp [data-baseweb="select"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

.stApp [data-baseweb="select"] svg {
    fill: #111827 !important;
    color: #111827 !important;
}

/* Dropdown popover portal (mounted outside .stApp in DOM!) */
[data-baseweb="popover"],
[data-baseweb="menu"],
[role="listbox"],
ul[data-testid="stSelectboxVirtualDropdown"] {
    background-color: #ffffff !important;
    color: #111827 !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 10px !important;
    box-shadow: 0 10px 26px rgba(17, 24, 39, 0.16) !important;
}

[role="option"],
[role="option"] *,
[data-baseweb="menu"] li,
[data-baseweb="menu"] li * {
    background-color: transparent !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

[role="option"]:hover,
[role="option"][aria-selected="true"],
[data-baseweb="menu"] li:hover {
    background-color: #e6f4ea !important;
    color: #0f3d23 !important;
}

[role="option"]:hover *,
[role="option"][aria-selected="true"] * {
    color: #0f3d23 !important;
    -webkit-text-fill-color: #0f3d23 !important;
}

/* Buttons & Link Buttons */
.stButton > button,
.stFormSubmitButton > button,
.stLinkButton > a {
    background-color: var(--brand-green) !important;
    color: var(--text-on-dark) !important;
    border: 1px solid var(--brand-green) !important;
    border-radius: 10px !important;
    min-height: 42px !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    padding: 0.45rem 1rem !important;
    text-decoration: none !important;
    transition: background-color 0.15s ease, transform 0.1s ease;
}

.stButton > button *,
.stFormSubmitButton > button *,
.stLinkButton > a * {
    color: var(--text-on-dark) !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover,
.stLinkButton > a:hover {
    background-color: var(--brand-green-hover) !important;
    border-color: var(--brand-green-hover) !important;
    color: var(--text-on-dark) !important;
}

.stButton > button[kind="secondary"],
.stButton > button[data-testid="stBaseButton-secondary"],
.stFormSubmitButton > button[kind="secondary"],
.stFormSubmitButton > button[data-testid="stBaseButton-secondary"] {
    background-color: #ffffff !important;
    color: #111827 !important;
    border: 1.5px solid var(--border-input) !important;
}

.stButton > button[kind="secondary"] *,
.stButton > button[data-testid="stBaseButton-secondary"] *,
.stFormSubmitButton > button[kind="secondary"] *,
.stFormSubmitButton > button[data-testid="stBaseButton-secondary"] * {
    color: #111827 !important;
}

.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover,
.stFormSubmitButton > button[kind="secondary"]:hover,
.stFormSubmitButton > button[data-testid="stBaseButton-secondary"]:hover {
    background-color: #e6f4ea !important;
    border-color: var(--brand-green) !important;
    color: #0f3d23 !important;
}

.stButton > button[kind="secondary"]:hover *,
.stButton > button[data-testid="stBaseButton-secondary"]:hover *,
.stFormSubmitButton > button[kind="secondary"]:hover *,
.stFormSubmitButton > button[data-testid="stBaseButton-secondary"]:hover * {
    color: #0f3d23 !important;
}

.stButton > button:disabled,
.stFormSubmitButton > button:disabled {
    background-color: #d1d5db !important;
    border-color: #9ca3af !important;
    color: #374151 !important;
    opacity: 1 !important;
}

.stButton > button:disabled * {
    color: #374151 !important;
}

/* Alerts (success / info / warning / error) — guaranteed high contrast */
[data-testid="stAlert"] {
    border-radius: 10px !important;
    opacity: 1 !important;
}

[data-testid="stAlert"] *,
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] code {
    color: #111827 !important;
    opacity: 1 !important;
}

[data-testid="stNotificationContentSuccess"],
div:has(> [data-testid="stNotificationContentSuccess"]) {
    background-color: #e6f4ea !important;
    border-color: #1e7e46 !important;
}

[data-testid="stNotificationContentInfo"],
div:has(> [data-testid="stNotificationContentInfo"]) {
    background-color: #e8f0fe !important;
    border-color: #1d4ed8 !important;
}

[data-testid="stNotificationContentWarning"],
div:has(> [data-testid="stNotificationContentWarning"]) {
    background-color: #fef3c7 !important;
    border-color: #b45309 !important;
}

[data-testid="stNotificationContentError"],
div:has(> [data-testid="stNotificationContentError"]) {
    background-color: #fee2e2 !important;
    border-color: #b91c1c !important;
}

/* Inline code contrast */
.stApp code {
    background-color: #e5ece7 !important;
    color: #0f3d23 !important;
    padding: 0.1rem 0.35rem;
    border-radius: 5px;
    font-weight: 600;
}

/* Header & status badge */
.portal-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 4px 0 8px 0;
}

.brand {
    font-size: 1.45rem;
    font-weight: 800;
    color: #0f3d23;
    letter-spacing: 0.01em;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 700;
    white-space: nowrap;
}

.status-online {
    background: #dcfce7;
    color: #14532d;
    border: 1px solid #86efac;
}

.status-offline {
    background: #fee2e2;
    color: #7f1d1d;
    border: 1px solid #fca5a5;
}

/* Heroes — crisp light text on dark green overlay */
.hero {
    min-height: 290px;
    border-radius: 20px;
    overflow: hidden;
    background:
        linear-gradient(
            90deg,
            rgba(15, 52, 31, 0.95) 0%,
            rgba(15, 52, 31, 0.85) 45%,
            rgba(15, 52, 31, 0.25) 100%
        ),
        url("https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1400&q=85");
    background-color: #14472a;
    background-size: cover;
    background-position: center;
    display: flex;
    align-items: center;
    padding: 36px 48px;
    box-sizing: border-box;
    margin: 12px 0 24px 0;
}

.hero-content {
    max-width: 580px;
    color: var(--text-on-dark);
}

.hero-label {
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    margin-bottom: 10px;
    color: #d1fae5;
}

.hero-title {
    font-size: 2.35rem;
    line-height: 1.15;
    font-weight: 800;
    margin-bottom: 12px;
    color: var(--text-on-dark);
}

.hero-text {
    font-size: 1rem;
    line-height: 1.6;
    color: #f3f4f6;
    margin-bottom: 8px;
}

.service-hero {
    min-height: 170px;
    border-radius: 18px;
    overflow: hidden;
    display: flex;
    align-items: center;
    padding: 28px 36px;
    margin: 10px 0 20px 0;
    box-sizing: border-box;
    background-color: #14472a;
    background-size: cover;
    background-position: center;
    position: relative;
}

.service-hero-content {
    color: var(--text-on-dark);
    max-width: 650px;
    position: relative;
    z-index: 2;
}

.service-label {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    margin-bottom: 6px;
    color: #d1fae5;
}

.service-title {
    font-size: 1.85rem;
    line-height: 1.18;
    font-weight: 800;
    margin-bottom: 6px;
    color: var(--text-on-dark);
}

.service-description {
    font-size: 0.95rem;
    line-height: 1.5;
    color: #f3f4f6;
}

/* Section titles & Cards */
.section-title {
    text-align: center;
    color: #0f3d23;
    font-size: 1.45rem;
    font-weight: 800;
    margin: 10px 0 18px 0;
}

.service-card,
.info-card,
.scheme-card,
.crop-card,
.history-card {
    background: var(--bg-surface);
    border: 1.5px solid var(--border-subtle);
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 2px 10px rgba(17, 24, 39, 0.05);
    color: var(--text-primary);
}

.service-card {
    min-height: 140px;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
    margin-bottom: 8px;
}

.service-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(27, 94, 56, 0.12);
}

.card-icon {
    font-size: 1.65rem;
    margin-bottom: 8px;
}

.card-title {
    color: #0f3d23;
    font-size: 1.05rem;
    font-weight: 700;
    margin-bottom: 6px;
}

.card-text {
    color: var(--text-secondary);
    font-size: 0.9rem;
    line-height: 1.5;
}

.scheme-card {
    margin-bottom: 12px;
}

.scheme-card-title {
    color: #0f3d23;
    font-size: 1.05rem;
    font-weight: 700;
    margin-bottom: 6px;
}

.scheme-card-body {
    color: var(--text-primary);
    font-size: 0.92rem;
    line-height: 1.5;
    margin-bottom: 6px;
}

.scheme-card-meta {
    color: var(--text-secondary);
    font-size: 0.88rem;
    line-height: 1.45;
    margin-bottom: 8px;
}

.crop-card {
    margin-bottom: 10px;
    border-left: 5px solid var(--brand-green);
}

.crop-card-secondary {
    border-left-color: #2563eb;
}

.history-card {
    padding: 12px 16px;
    margin-bottom: 8px;
    font-size: 0.92rem;
    line-height: 1.45;
}

.history-tag {
    display: inline-block;
    background: var(--bg-muted);
    color: #0f3d23;
    border: 1px solid var(--border-subtle);
    border-radius: 6px;
    padding: 1px 8px;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    margin-right: 8px;
}

/* Responsive adjustments */
@media (max-width: 768px) {
    .block-container {
        padding-left: 0.9rem;
        padding-right: 0.9rem;
    }
    .hero {
        padding: 24px 20px;
        min-height: 220px;
    }
    .hero-title {
        font-size: 1.7rem;
    }
    .service-hero {
        padding: 20px;
        min-height: 140px;
    }
    .service-title {
        font-size: 1.4rem;
    }
    .brand {
        font-size: 1.15rem;
    }
}
</style>
"""


def inject_portal_styles() -> None:
    st.markdown(PORTAL_CSS, unsafe_allow_html=True)


def render_service_hero(label: str, title: str, description: str, image_url: str) -> None:
    safe_label = html.escape(label)
    safe_title = html.escape(title)
    safe_desc = html.escape(description)
    st.markdown(
        f"""
        <div class="service-hero" style="
            background-image:
            linear-gradient(90deg, rgba(15, 52, 31, 0.95), rgba(15, 52, 31, 0.35)),
            url('{image_url}');
        ">
            <div class="service-hero-content">
                <div class="service-label">{safe_label}</div>
                <div class="service-title">{safe_title}</div>
                <div class="service-description">{safe_desc}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
