"""Government schemes page view."""

import streamlit as st

from frontend.api_client import list_schemes, search_scheme
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT

SCHEMES_HERO_IMG = (
    "https://commons.wikimedia.org/wiki/Special:Redirect/file/"
    "P.%20Chidambaram%20handing%20over%20the%20policy%20papers%20and%20card%20to%20a%20farmer%2C%20"
    "at%20the%20launch%20of%20the%20Mediclaim%20facility%20for%20Farmers%2C%20under%20the%20Dena%20"
    "Kisan%20Credit%20Card%20Scheme%2C%20in%20New%20Delhi.%20The%20Minister%20of%20State%20for%20"
    "Finance%20%281%29.jpg?utm_source=chatgpt.com"
)


def render_schemes(language: str) -> None:
    t = TEXT[language]["schemes"]

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], SCHEMES_HERO_IMG)
    st.markdown("---")

    catalog = list_schemes(language)
    if catalog.get("live_portal_note"):
        st.info(catalog["live_portal_note"])
    if catalog.get("live_portal_url"):
        st.link_button(t["portal_btn"], catalog["live_portal_url"])

    query = st.text_input(t["query_label"])
    if query:
        result = search_scheme(query, language)
        if result.get("success"):
            st.success(result["message"])
            autoplay_backend_audio(result.get("audio_url"))
        elif result.get("message") == "scheme_not_found":
            st.error(t["empty"])
        else:
            st.error(result.get("message", t["empty"]))

    st.markdown("---")
    st.subheader(t["list_title"])

    for scheme in catalog.get("schemes", []):
        st.markdown(f"**🏛 {scheme['name']}**")
        st.caption(scheme["benefit"])
        st.markdown(f"[🔗 Official details / application]({scheme['url']})")

    st.markdown("---")
    st.caption(t["caption"])

    st.markdown("---")
    if st.button(t["back"]):
        st.session_state.page = "menu"
        st.rerun()
