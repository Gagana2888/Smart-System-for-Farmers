"""Kiosk webcam preview and welcome greeting widget backed by FastAPI."""

import streamlit as st

from frontend.api_client import (
    get_kiosk_frame_bytes,
    get_kiosk_status,
    get_welcome_audio_url,
)
from frontend.components.audio_player import autoplay_backend_audio
from frontend.translations import TEXT


@st.fragment(run_every=0.3)
def render_kiosk_widget(language: str) -> None:
    """Poll backend person-detector status and play greeting when a farmer arrives."""
    t = TEXT[language]["kiosk"]
    status = get_kiosk_status()

    if status.get("backend_offline"):
        st.caption(f"📷 {t['unavailable']}")
        return

    frame_bytes = get_kiosk_frame_bytes()

    _left, right = st.columns([5, 1])
    with right:
        if frame_bytes:
            st.image(frame_bytes, width=150)
        else:
            st.caption(t["starting"])

        if status.get("person_present"):
            st.success(t["present"])
        elif status.get("confirming"):
            st.info(t["confirming"])
        elif status.get("camera_ready"):
            st.caption(t["waiting"])
        else:
            st.warning(status.get("camera_error") or t["unavailable"])

    last_event = st.session_state.get("person_greeting_event", 0)
    current_event = status.get("greeting_event", 0)
    if current_event > last_event:
        st.session_state.person_greeting_event = current_event
        audio_url = get_welcome_audio_url(language)
        autoplay_backend_audio(audio_url)
