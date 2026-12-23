"""Audio playback helper that fetches MP3 audio from the backend API."""

import base64
import streamlit as st
import streamlit.components.v1 as components

from frontend.api_client import fetch_audio_bytes


def autoplay_backend_audio(audio_url: str | None) -> None:
    """Fetch audio bytes from the backend and autoplay in the browser."""
    if not audio_url:
        return
    audio_bytes = fetch_audio_bytes(audio_url)
    if not audio_bytes:
        return

    b64 = base64.b64encode(audio_bytes).decode()
    audio_html = f"""
    <audio id="reportAudio" autoplay>
        <source src="data:audio/mp3;base64,{b64}" type="audio/mpeg">
    </audio>
    <script>
        const audio = document.getElementById("reportAudio");
        if (audio) {{
            audio.play().catch(function(error) {{
                console.log("Autoplay blocked by browser:", error);
            }});
        }}
    </script>
    """
    components.html(audio_html, height=0)
