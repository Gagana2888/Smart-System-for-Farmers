"""Farmer Services navigation menu view (zero blocking API calls)."""

import html
import streamlit as st

from frontend.translations import TEXT


def _navigate(target_page: str) -> None:
    st.session_state.page = target_page


def render_menu(language: str) -> None:
    t = TEXT[language]["menu"]
    home_t = TEXT[language]["home"]

    back_col, _ = st.columns([1.4, 4.6])
    with back_col:
        st.button(
            t["back_home"],
            key="menu_back_home_top",
            type="secondary",
            use_container_width=True,
            on_click=_navigate,
            args=("home",),
        )

    st.markdown(
        f'<div class="section-title">{html.escape(t["title"])}</div>',
        unsafe_allow_html=True,
    )

    cards = [
        ("weather", home_t["cards"][0], t["weather_btn"]),
        ("schemes", home_t["cards"][2], t["schemes_btn"]),
        ("crop", home_t["cards"][1], t["crop_btn"]),
        ("advisory", home_t["cards"][3], t["advisory_btn"]),
    ]

    cols = st.columns(4)
    for col, (page_key, (icon, card_title, card_desc), btn_label) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="service-card">
                    <div class="card-icon">{icon}</div>
                    <div class="card-title">{html.escape(card_title)}</div>
                    <div class="card-text">{html.escape(card_desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                btn_label,
                key=f"menu_btn_{page_key}",
                type="primary",
                use_container_width=True,
                on_click=_navigate,
                args=(page_key,),
            )
