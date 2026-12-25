"""Audio playback helper that fetches MP3 audio from the backend API and caches bytes."""

import streamlit as st

from frontend.api_client import fetch_audio_bytes
from frontend.translations import TEXT


@st.cache_data(ttl=120, show_spinner=False)
def _cached_audio_bytes(audio_url: str) -> bytes | None:
    return fetch_audio_bytes(audio_url)


def autoplay_backend_audio(
    audio_url: str | None,
    autoplay: bool = True,
    replay_key: str | None = None,
    language: str = "English",
) -> None:
    """Fetch audio bytes from the backend and render a reliable player with replay."""
    if not audio_url:
        return
    audio_bytes = _cached_audio_bytes(audio_url)
    if not audio_bytes:
        return

    should_play = autoplay
    if replay_key:
        btn_label = TEXT.get(language, TEXT["English"])["common"]["replay_audio"]
        if st.button(btn_label, key=f"replay_{replay_key}", type="secondary"):
            should_play = True

    st.audio(audio_bytes, format="audio/mp3", autoplay=should_play)
