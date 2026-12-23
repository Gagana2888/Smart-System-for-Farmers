"""Farmer Services navigation menu view."""

import streamlit as st

from frontend.translations import TEXT


def render_menu(language: str) -> None:
    t = TEXT[language]["menu"]

    st.markdown(
        f'<div class="section-title">{t["title"]}</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        if st.button(t["weather_btn"], use_container_width=True):
            st.session_state.page = "weather"
            st.rerun()

    with c2:
        if st.button(t["schemes_btn"], use_container_width=True):
            st.session_state.page = "schemes"
            st.rerun()

    with c3:
        if st.button(t["crop_btn"], use_container_width=True):
            st.session_state.page = "crop"
            st.rerun()

    with c4:
        if st.button(t["advisory_btn"], use_container_width=True):
            st.session_state.page = "advisory"
            st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button(t["back_home"], use_container_width=True):
        st.session_state.page = "home"
        st.rerun()
