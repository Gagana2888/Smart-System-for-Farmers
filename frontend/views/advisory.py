"""Unified AI Advisory page view using st.form for reliable submission and crisp contrast."""

import html
import streamlit as st

from frontend.api_client import ask_advisory, get_query_history
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT

ADVISORY_HERO_IMG = (
    "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1400&q=85"
)


def _back_to_menu() -> None:
    st.session_state.page = "menu"


@st.cache_data(ttl=10, show_spinner=False)
def _cached_history(limit: int = 5) -> dict:
    return get_query_history(limit=limit)


def render_advisory(language: str) -> None:
    t = TEXT[language]["advisory"]
    common = TEXT[language]["common"]

    back_col, _ = st.columns([1.4, 4.6])
    with back_col:
        st.button(
            t["back"],
            key="advisory_back_top",
            type="secondary",
            use_container_width=True,
            on_click=_back_to_menu,
        )

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], ADVISORY_HERO_IMG)

    with st.form("advisory_query_form", clear_on_submit=False):
        raw_query = st.text_input(
            t["query_label"],
            placeholder=t["query_placeholder"],
            key="advisory_query_input",
        )
        submitted = st.form_submit_button(t["ask_btn"], type="primary")

    if submitted:
        cleaned_query = raw_query.strip()
        if not cleaned_query:
            st.warning(common["enter_query_error"])
            st.session_state.pop("advisory_last_result", None)
        else:
            with st.spinner(t["analyzing"]):
                result = ask_advisory(cleaned_query, language)
            st.session_state["advisory_last_result"] = {
                "query": cleaned_query,
                "result": result,
                "autoplay_pending": True,
            }
            _cached_history.clear()

    cached = st.session_state.get("advisory_last_result")
    if cached:
        result = cached["result"]
        st.markdown(
            f'<div class="info-card"><strong>{html.escape(common["submitted_query"])}</strong> '
            f'{html.escape(cached["query"])}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        if result.get("success"):
            intent = (result.get("data") or {}).get("intent")
            if intent:
                st.caption(f"{t['intent_label']}: {intent.title()}")
            st.success(result["message"])
            should_autoplay = bool(cached.get("autoplay_pending"))
            cached["autoplay_pending"] = False
            autoplay_backend_audio(
                result.get("audio_url"),
                autoplay=should_autoplay,
                replay_key="advisory",
                language=language,
            )
        else:
            st.error(result.get("message", "❌ Unable to process your question."))

    st.markdown("---")
    st.subheader(t["history_title"])
    history_resp = _cached_history(limit=5)
    if history_resp.get("success") is False:
        st.warning(history_resp.get("message", "❌ Unable to load recent queries."))
    else:
        items = history_resp.get("history", [])
        if not items:
            st.caption(t["no_history"])
        for item in items:
            service = html.escape(str(item.get("service", "")))
            q_text = html.escape(str(item.get("query_text", "")))
            summary = html.escape(str(item.get("result_summary", "")))
            st.markdown(
                f"""
                <div class="history-card">
                    <span class="history-tag">{service}</span>
                    <strong>{q_text}</strong> → {summary}
                </div>
                """,
                unsafe_allow_html=True,
            )
