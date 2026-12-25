"""Home landing page view."""

import html
import streamlit as st

from frontend.components.kiosk_widget import render_kiosk_widget
from frontend.translations import TEXT


def _go_menu() -> None:
    st.session_state.page = "menu"


def render_home(language: str) -> None:
    t = TEXT[language]["home"]

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-content">
                <div class="hero-label">{html.escape(t["hero_label"])}</div>
                <div class="hero-title">{t["hero_title"]}</div>
                <div class="hero-text">{html.escape(t["hero_text"])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="section-title">{html.escape(t["section_title"])}</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    for col, (icon, title, desc) in zip(cols, t["cards"]):
        with col:
            st.markdown(
                f"""
                <div class="service-card">
                    <div class="card-icon">{icon}</div>
                    <div class="card-title">{html.escape(title)}</div>
                    <div class="card-text">{html.escape(desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    cta_col, _spacer = st.columns([1.6, 4.4])
    with cta_col:
        st.button(
            t["explore_btn"],
            key="home_explore_btn",
            type="primary",
            use_container_width=True,
            on_click=_go_menu,
        )

    render_kiosk_widget(language)
