"""Home landing page view."""

import streamlit as st

from frontend.components.kiosk_widget import render_kiosk_widget
from frontend.translations import TEXT


def render_home(language: str) -> None:
    t = TEXT[language]["home"]

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-content">
                <div class="hero-label">{t["hero_label"]}</div>
                <div class="hero-title">{t["hero_title"]}</div>
                <div class="hero-text">{t["hero_text"]}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="section-title">{t["section_title"]}</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    for col, (icon, title, desc) in zip(cols, t["cards"]):
        with col:
            st.markdown(
                f"""
                <div class="service-card">
                    <div class="card-icon">{icon}</div>
                    <div class="card-title">{title}</div>
                    <div class="card-text">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    render_kiosk_widget(language)

    if st.button(t["explore_btn"]):
        st.session_state.page = "menu"
        st.rerun()
