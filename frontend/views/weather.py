"""Weather assistance page view."""

import streamlit as st

from frontend.api_client import query_weather
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT

WEATHER_HERO_IMG = (
    "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1400&q=85"
)


def render_weather(language: str) -> None:
    t = TEXT[language]["weather"]

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], WEATHER_HERO_IMG)
    st.markdown("---")
    query = st.text_input(t["query_label"])
    st.markdown("---")

    if query:
        with st.spinner(t["analyzing"]):
            result = query_weather(query, language)

        if result.get("success"):
            st.success(result["message"])
            autoplay_backend_audio(result.get("audio_url"))
        elif result.get("message") == "not_weather_query":
            st.warning(t["weather_warning"])
        elif result.get("message") == "city_not_detected":
            st.error(t["city_error"])
        else:
            st.error(result.get("message", "❌ Unable to retrieve weather information."))

    st.markdown("---")
    if st.button(t["back"]):
        st.session_state.page = "menu"
        st.rerun()
