"""Government schemes page view with high-contrast cards, caching, and explicit search."""

import html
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
    "Finance%20%281%29.jpg"
)


def _back_to_menu() -> None:
    st.session_state.page = "menu"


@st.cache_data(ttl=60, show_spinner=False)
def _cached_schemes_catalog(language: str) -> dict:
    return list_schemes(language)


def render_schemes(language: str) -> None:
    t = TEXT[language]["schemes"]
    common = TEXT[language]["common"]

    back_col, _ = st.columns([1.4, 4.6])
    with back_col:
        st.button(
            t["back"],
            key="schemes_back_top",
            type="secondary",
            use_container_width=True,
            on_click=_back_to_menu,
        )

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], SCHEMES_HERO_IMG)

    catalog = _cached_schemes_catalog(language)
    if catalog.get("success") is False:
        st.error(catalog.get("message", "❌ Unable to load schemes catalog."))
    else:
        if catalog.get("live_portal_note"):
            st.info(catalog["live_portal_note"])
        if catalog.get("live_portal_url"):
            st.link_button(t["portal_btn"], catalog["live_portal_url"])

    with st.form("schemes_search_form", clear_on_submit=False):
        raw_query = st.text_input(
            t["query_label"],
            placeholder=t["query_placeholder"],
            key="schemes_query_input",
        )
        submitted = st.form_submit_button(t["search_btn"], type="primary")

    if submitted:
        cleaned_query = raw_query.strip()
        if not cleaned_query:
            st.warning(t["empty_query"])
            st.session_state.pop("scheme_last_result", None)
        else:
            cache_key = (cleaned_query, language)
            cached = st.session_state.get("scheme_last_result")
            if (
                not cached
                or cached.get("key") != cache_key
                or not cached["result"].get("success")
            ):
                with st.spinner(t["searching"]):
                    result = search_scheme(cleaned_query, language)
                st.session_state["scheme_last_result"] = {
                    "key": cache_key,
                    "query": cleaned_query,
                    "result": result,
                    "autoplay_pending": True,
                }
            else:
                cached["autoplay_pending"] = True

    cached = st.session_state.get("scheme_last_result")
    if cached:
        result = cached["result"]
        st.markdown(
            f'<div class="info-card"><strong>{html.escape(common["submitted_query"])}</strong> '
            f'{html.escape(cached["query"])}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        if result.get("success"):
            st.success(result["message"])
            should_autoplay = bool(cached.get("autoplay_pending"))
            cached["autoplay_pending"] = False
            autoplay_backend_audio(
                result.get("audio_url"),
                autoplay=should_autoplay,
                replay_key="schemes",
                language=language,
            )
        elif result.get("message") == "scheme_not_found":
            st.error(t["empty"])
        else:
            st.error(result.get("message", t["empty"]))

    st.markdown("---")
    st.subheader(t["list_title"])

    for scheme in catalog.get("schemes", []):
        name = html.escape(str(scheme.get("name", "")))
        benefit = html.escape(str(scheme.get("benefit", "")))
        eligibility = html.escape(str(scheme.get("eligibility", "")))
        url = html.escape(str(scheme.get("url", "#")), quote=True)
        link_label = html.escape(t["link_label"])

        eligibility_html = (
            f'<div class="scheme-card-meta"><strong>{html.escape(t["eligibility_label"])}:</strong> {eligibility}</div>'
            if eligibility
            else ""
        )
        st.markdown(
            f"""
            <div class="scheme-card">
                <div class="scheme-card-title">🏛 {name}</div>
                <div class="scheme-card-body"><strong>{html.escape(t["benefit_label"])}:</strong> {benefit}</div>
                {eligibility_html}
                <a href="{url}" target="_blank" rel="noopener noreferrer">{link_label}</a>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption(t["caption"])
