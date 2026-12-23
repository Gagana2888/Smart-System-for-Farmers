"""Crop recommendation page view."""

import streamlit as st

from frontend.api_client import recommend_crop
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT

CROP_HERO_IMG = (
    "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1400&q=85"
)

SOIL_TYPES = [
    "Black Soil",
    "Red Soil",
    "Red Loamy Soil",
    "Laterite Soil",
    "Alluvial Soil",
    "Sandy Soil",
    "Clayey Soil",
]


def render_crop(language: str) -> None:
    t = TEXT[language]["crop"]

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], CROP_HERO_IMG)

    city = st.text_input(t["city"])
    soil_type = st.selectbox(t["soil"], SOIL_TYPES)

    st.subheader(t["nutrient"])
    N = st.number_input(t["nitrogen"], min_value=0.0, max_value=140.0, value=50.0)
    P = st.number_input(t["phosphorus"], min_value=0.0, max_value=145.0, value=50.0)
    K = st.number_input(t["potassium"], min_value=0.0, max_value=205.0, value=50.0)
    ph = st.number_input(t["ph"], min_value=3.5, max_value=10.0, value=6.5)

    if st.button(t["recommend"]):
        if not city.strip():
            st.error(t["weather_error"])
        else:
            with st.spinner(t["analyzing"]):
                result = recommend_crop(city.strip(), soil_type, N, P, K, ph, language)

            if result.get("success"):
                st.success(result["message"])
                autoplay_backend_audio(result.get("audio_url"))
            else:
                st.error(result.get("message", "❌ Unable to recommend crop."))

    st.markdown("---")
    if st.button(t["back"]):
        st.session_state.page = "menu"
        st.rerun()
