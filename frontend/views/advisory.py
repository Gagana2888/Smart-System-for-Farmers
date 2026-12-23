"""Unified AI Advisory page view powered by the backend NLP query router."""

import streamlit as st

from frontend.api_client import ask_advisory, get_query_history
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT

ADVISORY_HERO_IMG = (
    "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1400&q=85"
)


def render_advisory(language: str) -> None:
    t = TEXT[language]["advisory"]

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], ADVISORY_HERO_IMG)
    st.markdown("---")

    query = st.text_input(t["query_label"])
    if st.button(t["ask_btn"]) and query.strip():
        with st.spinner(t["analyzing"]):
            result = ask_advisory(query.strip(), language)

        if result.get("success"):
            st.success(result["message"])
            autoplay_backend_audio(result.get("audio_url"))
        else:
            st.error(result.get("message", "❌ Unable to process your question."))

    st.markdown("---")
    st.subheader(t["history_title"])
    history_resp = get_query_history(limit=5)
    for item in history_resp.get("history", []):
        st.caption(f"[{item['service']}] {item['query_text']} → {item['result_summary']}")

    st.markdown("---")
    if st.button(t["back"]):
        st.session_state.page = "menu"
        st.rerun()
