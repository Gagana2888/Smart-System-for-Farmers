"""Weather API endpoints."""

import logging
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import StandardResponse, WeatherQueryRequest
from backend.services.city_service import extract_city
from backend.services.router_service import detect_intent
from backend.services.speech_service import (
    generate_audio,
    get_lang_code,
    translate_text,
    translate_to_english,
)
from backend.services.weather_service import get_weather
from database.db import log_query_history

logger = logging.getLogger(__name__)


def _handle_weather_query(payload: WeatherQueryRequest) -> dict:
    query = payload.query.strip()
    english_query, _ = translate_to_english(query, payload.language)

    city = extract_city(english_query)
    intent = detect_intent(english_query)
    # Accept bare city names like "Bengaluru" or "Mysore" directly as weather queries
    if intent != "weather" and not city:
        return StandardResponse(
            success=False,
            message="not_weather_query",
            errors=["Query does not appear to be weather-related."],
        ).model_dump()

    if not city:
        return StandardResponse(
            success=False,
            message="city_not_detected",
            errors=["City not detected in your query."],
        ).model_dump()

    weather_data = get_weather(city)
    if not isinstance(weather_data, dict):
        return StandardResponse(
            success=False,
            message=str(weather_data),
            errors=[str(weather_data)],
        ).model_dump()

    weather_text_en = (
        f"Weather in {weather_data['city']}\n\n"
        f"Temperature: {weather_data['temperature']}°C\n"
        f"Condition: {weather_data['condition']}\n"
        f"Humidity: {weather_data['humidity']}%\n"
        f"Wind Speed: {weather_data['wind_speed']} m/s\n"
        f"Rainfall: {weather_data['rainfall']} mm\n\n"
        f"Farming Advice: {weather_data['advice']}"
    )

    target_lang = get_lang_code(payload.language)
    if target_lang != "en":
        translated_text, ok = translate_text(weather_text_en, source="en", target=target_lang)
        display_text = translated_text
        lang_code = target_lang if ok else "en"
    else:
        display_text = weather_text_en
        lang_code = "en"

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(
            display_text, lang_code, "weather_report.mp3", unique=True
        )
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history(
            "weather",
            query,
            payload.language,
            f"{weather_data['city']}: {weather_data['temperature']}C",
        )
    except Exception as exc:
        logger.warning("Failed to log weather query history: %s", exc)

    return StandardResponse(
        success=True,
        message=display_text,
        data=weather_data,
        audio_filename=audio_filename,
        audio_url=audio_url,
    ).model_dump()


async def weather_query(request: Request) -> JSONResponse:
    """Answer a natural-language weather query for an Indian city."""
    payload, err = await parse_json_body(request, WeatherQueryRequest)
    if err:
        return err

    result = await run_in_threadpool(_handle_weather_query, payload)
    return JSONResponse(result)


routes = [
    Route("/api/weather/query", weather_query, methods=["POST"]),
]
