"""Weather API endpoints."""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import StandardResponse, WeatherQueryRequest
from backend.services.city_service import extract_city
from backend.services.router_service import detect_intent
from backend.services.speech_service import generate_audio, translate_text
from backend.services.weather_service import get_weather
from database.db import log_query_history


async def weather_query(request: Request) -> JSONResponse:
    """Answer a natural-language weather query for an Indian city."""
    payload, err = await parse_json_body(request, WeatherQueryRequest)
    if err:
        return err

    query = payload.query.strip()
    english_query = query
    if payload.language == "ಕನ್ನಡ":
        english_query, _ = translate_text(query, source="kn", target="en")

    intent = detect_intent(english_query)
    if intent != "weather":
        resp = StandardResponse(
            success=False,
            message="not_weather_query",
            errors=["Query does not appear to be weather-related."],
        )
        return JSONResponse(resp.model_dump())

    city = extract_city(english_query)
    if not city:
        resp = StandardResponse(
            success=False,
            message="city_not_detected",
            errors=["City not detected in your query."],
        )
        return JSONResponse(resp.model_dump())

    weather_data = get_weather(city)
    if not isinstance(weather_data, dict):
        resp = StandardResponse(
            success=False,
            message=str(weather_data),
            errors=[str(weather_data)],
        )
        return JSONResponse(resp.model_dump())

    weather_text_en = (
        f"Weather in {weather_data['city']}\n\n"
        f"Temperature: {weather_data['temperature']}°C\n"
        f"Condition: {weather_data['condition']}\n"
        f"Humidity: {weather_data['humidity']}%\n"
        f"Wind Speed: {weather_data['wind_speed']} m/s\n"
        f"Rainfall: {weather_data['rainfall']} mm\n\n"
        f"Farming Advice: {weather_data['advice']}"
    )

    if payload.language == "ಕನ್ನಡ":
        translated_text, ok = translate_text(weather_text_en, source="en", target="kn")
        display_text = translated_text
        lang_code = "kn" if ok else "en"
    else:
        display_text = weather_text_en
        lang_code = "en"

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(display_text, lang_code, "weather_report.mp3")
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history(
            "weather",
            query,
            payload.language,
            f"{weather_data['city']}: {weather_data['temperature']}C",
        )
    except Exception:
        pass

    resp = StandardResponse(
        success=True,
        message=display_text,
        data=weather_data,
        audio_filename=audio_filename,
        audio_url=audio_url,
    )
    return JSONResponse(resp.model_dump())


routes = [
    Route("/api/weather/query", weather_query, methods=["POST"]),
]
