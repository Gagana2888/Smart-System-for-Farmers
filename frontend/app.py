"""Main Streamlit frontend entry point for the Smart System for Farmers."""

import html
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


@st.cache_data(ttl=5, show_spinner=False)
def _cached_backend_health() -> bool:
    """Cache health probe briefly so language switching and clicks never lag."""
    return check_backend_health(timeout=1.0)


def _navigate(target_page: str) -> None:
    st.session_state.page = target_page


if "page" not in st.session_state:
    st.session_state.page = "home"

if "language" not in st.session_state:
    st.session_state.language = "English"

backend_online = _cached_backend_health()

# Header: brand + status badge + Home shortcut + instant language selector
header_brand, header_status, header_home, header_lang = st.columns([3.8, 1.5, 1.0, 1.2])

with header_lang:
    st.selectbox(
        "Language",
        ["English", "ಕನ್ನಡ"],
        key="language",
        label_visibility="collapsed",
    )

language = st.session_state.language
t = TEXT[language]

with header_brand:
    st.markdown(
        f"""
        <div class="portal-header">
            <div class="brand">{html.escape(t["brand"])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with header_status:
    if backend_online:
        st.markdown(
            f'<div class="status-badge status-online">● {html.escape(t["backend_online"])}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="status-badge status-offline">● {html.escape(t["backend_offline_badge"])}</div>',
            unsafe_allow_html=True,
        )

with header_home:
    st.button(
        t["nav"]["home"],
        key="header_home_btn",
        type="secondary" if st.session_state.page != "home" else "primary",
        use_container_width=True,
        on_click=_navigate,
        args=("home",),
    )

# Compact top navigation bar for direct switching between all services
nav_items = [
    ("menu", t["nav"]["menu"]),
    ("weather", t["nav"]["weather"]),
    ("schemes", t["nav"]["schemes"]),
    ("crop", t["nav"]["crop"]),
    ("advisory", t["nav"]["advisory"]),
]
nav_cols = st.columns(len(nav_items))
for col, (page_key, label) in zip(nav_cols, nav_items):
    with col:
        st.button(
            label,
            key=f"top_nav_{page_key}",
            type="primary" if st.session_state.page == page_key else "secondary",
            use_container_width=True,
            on_click=_navigate,
            args=(page_key,),
        )

if not backend_online:
    st.warning(t["backend_offline"])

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
