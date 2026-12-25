"""Crop recommendation page view with high-contrast inputs, top-3 cards, and soil guidance."""

import html
import streamlit as st

from frontend.api_client import recommend_crop
from frontend.components.audio_player import autoplay_backend_audio
from frontend.styles import render_service_hero
from frontend.translations import TEXT, format_soil_label

CROP_HERO_IMG = (
    "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1400&q=85"
)

SOIL_TYPES = [
    "Black Soil",
    "Red Soil",
    "Red Loamy Soil",
    "Laterite Soil",
    "Alluvial Soil",
    "Sandy Soil",
    "Clayey Soil",
]


def _back_to_menu() -> None:
    st.session_state.page = "menu"


def render_crop(language: str) -> None:
    t = TEXT[language]["crop"]

    back_col, _ = st.columns([1.4, 4.6])
    with back_col:
        st.button(
            t["back"],
            key="crop_back_top",
            type="secondary",
            use_container_width=True,
            on_click=_back_to_menu,
        )

    render_service_hero(t["hero_label"], t["hero_title"], t["hero_desc"], CROP_HERO_IMG)

    with st.form("crop_recommend_form", clear_on_submit=False):
        col_city, col_soil = st.columns(2)
        with col_city:
            city = st.text_input(
                t["city"],
                placeholder=t["city_placeholder"],
                key="crop_city_input",
            )
        with col_soil:
            soil_type = st.selectbox(
                t["soil"],
                SOIL_TYPES,
                format_func=lambda s: format_soil_label(s, language),
                key="crop_soil_select",
            )

        st.subheader(t["nutrient"])
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            N = st.number_input(t["nitrogen"], min_value=0.0, max_value=140.0, value=50.0, key="crop_n")
        with c2:
            P = st.number_input(t["phosphorus"], min_value=0.0, max_value=145.0, value=50.0, key="crop_p")
        with c3:
            K = st.number_input(t["potassium"], min_value=0.0, max_value=205.0, value=50.0, key="crop_k")
        with c4:
            ph = st.number_input(t["ph"], min_value=3.5, max_value=10.0, value=6.5, key="crop_ph")

        submitted = st.form_submit_button(t["recommend"], type="primary")

    if submitted:
        cleaned_city = city.strip()
        if not cleaned_city:
            st.error(t["weather_error"])
            st.session_state.pop("crop_last_result", None)
        else:
            inputs_key = (cleaned_city, soil_type, float(N), float(P), float(K), float(ph), language)
            cached = st.session_state.get("crop_last_result")
            if (
                not cached
                or cached.get("key") != inputs_key
                or not cached["result"].get("success")
            ):
                with st.spinner(t["analyzing"]):
                    result = recommend_crop(cleaned_city, soil_type, N, P, K, ph, language)
                st.session_state["crop_last_result"] = {
                    "key": inputs_key,
                    "result": result,
                    "autoplay_pending": True,
                }
            else:
                cached["autoplay_pending"] = True

    cached = st.session_state.get("crop_last_result")
    if cached:
        result = cached["result"]
        if not result.get("success"):
            st.error(result.get("message", "❌ Unable to recommend crop."))
            return

        data = result.get("data") or {}
        top_candidates = data.get("top_candidates") or []

        st.markdown("---")
        st.subheader(t["results_title"])

        if top_candidates:
            for idx, cand in enumerate(top_candidates, start=1):
                display_name = cand.get("crop_display") or str(cand.get("crop", "")).title()
                pct = cand.get("probability_pct")
                if pct is None:
                    pct = round(float(cand.get("probability", 0.0)) * 100.0, 2)
                match_text = t["match_yes"] if cand.get("soil_suitable") else t["match_no"]
                card_cls = "crop-card" if idx == 1 else "crop-card crop-card-secondary"
                st.markdown(
                    f"""
                    <div class="{card_cls}">
                        <div class="scheme-card-title">#{idx} 🌱 {html.escape(display_name)} — {pct:.2f}%</div>
                        <div class="scheme-card-meta">{html.escape(match_text)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.success(result["message"])

        col_soil_info, col_weather_info = st.columns(2)
        with col_soil_info:
            st.subheader(t["soil_title"])
            soil_display = data.get("soil_type_display") or format_soil_label(data.get("soil_type", ""), language)
            soil_note = data.get("soil_note", "")
            suitable_crops = ", ".join(data.get("suitable_crops_for_soil", []))
            crops_line = (
                f'<div class="scheme-card-meta"><strong>{html.escape(t["suitable_crops_label"])}:</strong> '
                f'{html.escape(suitable_crops)}</div>'
                if suitable_crops
                else ""
            )
            st.markdown(
                f"""
                <div class="info-card">
                    <div class="scheme-card-title">🪨 {html.escape(soil_display)}</div>
                    <div class="scheme-card-body">{html.escape(soil_note)}</div>
                    {crops_line}
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_weather_info:
            weather = data.get("weather") or {}
            st.subheader(t["weather_title"])
            st.markdown(
                f"""
                <div class="info-card">
                    <div class="scheme-card-title">📍 {html.escape(str(weather.get("city", "")))}</div>
                    <div class="scheme-card-body">
                        🌡 {weather.get("temperature", "—")}°C &nbsp;|&nbsp;
                        💧 {weather.get("humidity", "—")}% &nbsp;|&nbsp;
                        🌧 {weather.get("rainfall", "—")} mm
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        should_autoplay = bool(cached.get("autoplay_pending"))
        cached["autoplay_pending"] = False
        autoplay_backend_audio(
            result.get("audio_url"),
            autoplay=should_autoplay,
            replay_key="crop",
            language=language,
        )
