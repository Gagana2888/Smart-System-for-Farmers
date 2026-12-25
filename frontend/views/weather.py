"""Weather assistance page view (explicit submit + cached result per query & language)."""

import html
import streamlit as st

from frontend.api_client import query_weather
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT

WEATHER_HERO_IMG = (
    "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1400&q=85"
)


def _back_to_menu() -> None:
    st.session_state.page = "menu"


def render_weather(language: str) -> None:
    t = TEXT[language]["weather"]
    common = TEXT[language]["common"]

    back_col, _ = st.columns([1.4, 4.6])
    with back_col:
        st.button(
            t["back"],
            key="weather_back_top",
            type="secondary",
            use_container_width=True,
            on_click=_back_to_menu,
        )

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], WEATHER_HERO_IMG)

    with st.form("weather_query_form", clear_on_submit=False):
        raw_query = st.text_input(
            t["query_label"],
            placeholder=t["query_placeholder"],
            key="weather_query_input",
        )
        submitted = st.form_submit_button(t["submit_btn"], type="primary")

    if submitted:
        cleaned_query = raw_query.strip()
        if not cleaned_query:
            st.warning(t["empty_query"])
            st.session_state.pop("weather_last_result", None)
        else:
            cache_key = (cleaned_query, language)
            cached = st.session_state.get("weather_last_result")
            if (
                not cached
                or cached.get("key") != cache_key
                or not cached["result"].get("success")
            ):
                with st.spinner(t["analyzing"]):
                    result = query_weather(cleaned_query, language)
                st.session_state["weather_last_result"] = {
                    "key": cache_key,
                    "query": cleaned_query,
                    "language": language,
                    "result": result,
                    "autoplay_pending": True,
                }
            else:
                cached["autoplay_pending"] = True

    cached = st.session_state.get("weather_last_result")
    if cached:
        result = cached["result"]
        st.markdown(
            f'<div class="info-card"><strong>{html.escape(common["submitted_query"])}</strong> '
            f'{html.escape(cached["query"])}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        if result.get("success"):
            st.success(result["message"])
            should_autoplay = bool(cached.get("autoplay_pending"))
            cached["autoplay_pending"] = False
            autoplay_backend_audio(
                result.get("audio_url"),
                autoplay=should_autoplay,
                replay_key="weather",
                language=language,
            )
        elif result.get("message") == "not_weather_query":
            st.warning(t["weather_warning"])
        elif result.get("message") == "city_not_detected":
            st.error(t["city_error"])
        else:
            st.error(result.get("message", "❌ Unable to retrieve weather information."))
