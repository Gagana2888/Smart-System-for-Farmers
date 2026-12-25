"""Unified AI Advisory router connecting NLP intent detection to services."""

import logging
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import AdvisoryRequest, StandardResponse
from backend.services.city_service import extract_city
from backend.services.router_service import detect_intent
from backend.services.scheme_service import (
    format_scheme,
    get_localized_scheme,
    get_scheme_info,
)
from backend.services.speech_service import (
    generate_audio,
    get_lang_code,
    translate_text,
    translate_to_english,
)
from backend.services.weather_service import get_weather
from database.db import get_recent_history, log_query_history

logger = logging.getLogger(__name__)


def _handle_advisory(payload: AdvisoryRequest) -> dict:
    query = payload.query.strip()
    english_query, _ = translate_to_english(query, payload.language)

    intent = detect_intent(english_query)
    detected_city = extract_city(english_query)
    if intent == "general" and detected_city:
        intent = "weather"
    data = {"intent": intent, "query": query}
    already_localized = False

    if intent == "weather":
        city = extract_city(english_query)
        if not city:
            reply_en = (
                "I detected a weather question. Please include a city or district name "
                "(for example: 'What is the weather in Mysore?')."
            )
        else:
            weather_data = get_weather(city)
            if isinstance(weather_data, dict):
                data["weather"] = weather_data
                reply_en = (
                    f"Weather in {weather_data['city']}: {weather_data['temperature']}°C, "
                    f"{weather_data['condition']}, Humidity {weather_data['humidity']}%, "
                    f"Rainfall {weather_data['rainfall']} mm.\n\n"
                    f"Farming Advice: {weather_data['advice']}"
                )
            else:
                reply_en = str(weather_data)

    elif intent == "scheme":
        scheme = get_scheme_info(english_query)
        if scheme:
            data["scheme"] = get_localized_scheme(scheme, payload.language)
            reply_en = format_scheme(scheme, payload.language)
            already_localized = payload.language == "ಕನ್ನಡ"
        else:
            reply_en = (
                "I detected a government scheme question. Try asking about PM-KISAN, "
                "PMFBY (crop insurance), KCC, PM-KUSUM, Soil Health Card, AIF, PKVY, "
                "PDMC, NMNF, or PM-KMY — or visit the Government Schemes page to browse all."
            )

    elif intent == "crop":
        reply_en = (
            "For an accurate crop recommendation, please open the Crop Recommendation page "
            "and enter your city, soil type, Nitrogen (N), Phosphorus (P), Potassium (K), and soil pH. "
            "Our Random Forest model will combine your soil nutrients with live local weather!"
        )

    else:
        reply_en = (
            "I can help you with:\n"
            "1. Weather & Farming Advice (ask about weather in your city)\n"
            "2. Crop Recommendations (based on N, P, K, pH, soil type, and weather)\n"
            "3. Government Schemes (ask about PM-KISAN, Crop Insurance, KCC, Solar Pumps, etc.)"
        )

    target_lang = get_lang_code(payload.language)
    if already_localized:
        display_text = reply_en
        lang_code = "kn"
    elif target_lang != "en":
        display_text, ok = translate_text(reply_en, source="en", target=target_lang)
        lang_code = target_lang if ok else "en"
    else:
        display_text = reply_en
        lang_code = "en"

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(
            display_text, lang_code, "advisory_report.mp3", unique=True
        )
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history("advisory", query, payload.language, f"intent={intent}")
    except Exception as exc:
        logger.warning("Failed to log advisory query history: %s", exc)

    return StandardResponse(
        success=True,
        message=display_text,
        data=data,
        audio_filename=audio_filename,
        audio_url=audio_url,
    ).model_dump()


async def unified_advisory(request: Request) -> JSONResponse:
    """Route a general farming question to Weather, Schemes, Crop guidance, or General help."""
    payload, err = await parse_json_body(request, AdvisoryRequest)
    if err:
        return err

    result = await run_in_threadpool(_handle_advisory, payload)
    return JSONResponse(result)


async def recent_history(request: Request) -> JSONResponse:
    """Return recent farmer queries logged in SQLite."""
    try:
        limit = int(request.query_params.get("limit", "10"))
    except ValueError:
        limit = 10
    limit = max(1, min(limit, 50))
    history = await run_in_threadpool(get_recent_history, limit)
    return JSONResponse({"history": history})


routes = [
    Route("/api/advisory", unified_advisory, methods=["POST"]),
    Route("/api/advisory/history", recent_history, methods=["GET"]),
]
