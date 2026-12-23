"""Main Streamlit frontend entry point for the Smart System for Farmers."""

import os
from pathlib import Path
import sys
import streamlit as st

# Ensure project root is on sys.path when launched via `streamlit run frontend/app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from frontend.api_client import check_backend_health
from frontend.styles import inject_portal_styles
from frontend.translations import TEXT
from frontend.views.advisory import render_advisory
from frontend.views.crop import render_crop
from frontend.views.home import render_home
from frontend.views.menu import render_menu
from frontend.views.schemes import render_schemes
from frontend.views.weather import render_weather

st.set_page_config(
    page_title="Smart System for Farmers",
    page_icon="🌾",
    layout="wide",
)

inject_portal_styles()

if "page" not in st.session_state:
    st.session_state.page = "home"

if "language" not in st.session_state:
    st.session_state.language = "English"

# Header & global language selector
header_left, header_right = st.columns([5, 1])
with header_left:
    st.markdown(
        f"""
        <div class="portal-header">
            <div class="brand">{TEXT[st.session_state.language]["brand"]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with header_right:
    st.session_state.language = st.selectbox(
        "Language",
        ["English", "ಕನ್ನಡ"],
        index=["English", "ಕನ್ನಡ"].index(st.session_state.language),
        label_visibility="collapsed",
    )

language = st.session_state.language

if not check_backend_health():
    st.warning(TEXT[language]["backend_offline"])

# Route to active view
page = st.session_state.page
if page == "home":
    render_home(language)
elif page == "menu":
    render_menu(language)
elif page == "weather":
    render_weather(language)
elif page == "schemes":
    render_schemes(language)
elif page == "crop":
    render_crop(language)
elif page == "advisory":
    render_advisory(language)
else:
    render_home(language)
