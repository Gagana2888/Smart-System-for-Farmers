"""Kiosk webcam preview and welcome greeting widget backed by Starlette."""

import streamlit as st

from frontend.api_client import (
    get_kiosk_frame_bytes,
    get_kiosk_status,
    get_welcome_audio_url,
)
from frontend.components.audio_player import autoplay_backend_audio
from frontend.translations import TEXT


@st.fragment(run_every=1.0)
def render_kiosk_widget(language: str) -> None:
    """Poll backend person-detector status and play greeting when a farmer arrives."""
    t = TEXT[language]["kiosk"]
    status = get_kiosk_status()

    if status.get("backend_offline") or status.get("timeout"):
        st.caption(f"📷 {t['unavailable']}")
        return

    frame_bytes = get_kiosk_frame_bytes() if status.get("camera_ready") else None

    _left, right = st.columns([4.5, 1.5])
    with right:
        if frame_bytes:
            st.image(frame_bytes, width=160)
        elif not status.get("camera_error"):
            st.caption(t["starting"])

        if status.get("person_present"):
            st.success(t["present"])
        elif status.get("confirming"):
            st.info(t["confirming"])
        elif status.get("camera_ready"):
            st.caption(t["waiting"])
        else:
            st.warning(status.get("camera_error") or t["unavailable"])

    current_event = int(status.get("greeting_event", 0))
    if "person_greeting_event" not in st.session_state:
        st.session_state.person_greeting_event = current_event
        return

    if current_event > st.session_state.person_greeting_event:
        st.session_state.person_greeting_event = current_event
        audio_url = get_welcome_audio_url(language)
        autoplay_backend_audio(audio_url, autoplay=True, language=language)
