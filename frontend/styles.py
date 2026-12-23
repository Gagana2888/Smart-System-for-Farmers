"""Centralized CSS styles and reusable HTML hero/card helpers."""

import streamlit as st

PORTAL_CSS = """
<style>
html, body, [class*="css"] {
    font-family: 'Segoe UI', sans-serif;
}

.stApp {
    background: #f7faf7;
}

.block-container {
    max-width: 1200px;
    padding-top: 1rem;
    padding-bottom: 2rem;
}

#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { visibility: hidden; }

.portal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 4px 18px 4px;
}

.brand {
    font-size: 25px;
    font-weight: 700;
    color: #1f5c3a;
}

.hero {
    min-height: 310px;
    border-radius: 22px;
    overflow: hidden;
    background:
        linear-gradient(
            90deg,
            rgba(20, 62, 39, 0.94) 0%,
            rgba(20, 62, 39, 0.82) 42%,
            rgba(20, 62, 39, 0.20) 100%
        ),
        url("https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1400&q=85");
    background-size: cover;
    background-position: center;
    display: flex;
    align-items: center;
    padding: 40px 55px;
    box-sizing: border-box;
    margin-bottom: 28px;
}

.hero-content {
    max-width: 560px;
    color: white;
}

.hero-label {
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 12px;
    opacity: 0.9;
}

.hero-title {
    font-size: 40px;
    line-height: 1.1;
    font-weight: 700;
    margin-bottom: 14px;
}

.hero-text {
    font-size: 16px;
    line-height: 1.6;
    opacity: 0.92;
    margin-bottom: 22px;
}

.section-title {
    text-align: center;
    color: #244b35;
    font-size: 23px;
    font-weight: 700;
    margin: 8px 0 18px 0;
}

.service-card {
    background: white;
    border: 1px solid #e2ebe3;
    border-radius: 16px;
    padding: 20px 18px;
    min-height: 135px;
    box-shadow: 0 3px 12px rgba(31, 92, 58, 0.06);
    transition: all 0.2s ease;
}

.service-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 20px rgba(31, 92, 58, 0.12);
}

.card-icon {
    font-size: 25px;
    margin-bottom: 8px;
}

.card-title {
    color: #244b35;
    font-size: 16px;
    font-weight: 700;
    margin-bottom: 6px;
}

.card-text {
    color: #66736a;
    font-size: 13px;
    line-height: 1.45;
}

.stButton > button {
    background: #2f7048;
    color: white;
    border: none;
    border-radius: 9px;
    min-height: 42px;
    font-size: 15px;
    font-weight: 600;
}

.stButton > button:hover {
    background: #245b39;
    color: white;
    border: none;
}

.stTextInput > div > div > input,
.stSelectbox > div > div {
    border-radius: 9px;
}

.service-hero {
    min-height: 185px;
    border-radius: 20px;
    overflow: hidden;
    display: flex;
    align-items: center;
    padding: 30px 42px;
    margin: 8px 0 24px 0;
    box-sizing: border-box;
    background-size: cover;
    background-position: center;
    position: relative;
}

.service-hero-content {
    color: white;
    max-width: 620px;
    position: relative;
    z-index: 2;
}

.service-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 8px;
    opacity: 0.9;
}

.service-title {
    font-size: 30px;
    line-height: 1.15;
    font-weight: 700;
    margin-bottom: 8px;
}

.service-description {
    font-size: 14px;
    line-height: 1.5;
    opacity: 0.94;
}
</style>
"""


def inject_portal_styles() -> None:
    st.markdown(PORTAL_CSS, unsafe_allow_html=True)


def render_service_hero(label: str, title: str, description: str, image_url: str) -> None:
    st.markdown(
        f"""
        <div class="service-hero" style="
            background-image:
            linear-gradient(90deg, rgba(24, 70, 43, 0.94), rgba(24, 70, 43, 0.28)),
            url('{image_url}');
        ">
            <div class="service-hero-content">
                <div class="service-label">{label}</div>
                <div class="service-title">{title}</div>
                <div class="service-description">{description}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
