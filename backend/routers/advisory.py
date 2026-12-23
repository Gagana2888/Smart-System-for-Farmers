"""Unified AI Advisory router connecting NLP intent detection to services."""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import AdvisoryRequest, StandardResponse
from backend.services.city_service import extract_city
from backend.services.router_service import detect_intent
from backend.services.scheme_service import format_scheme, get_scheme_info
from backend.services.speech_service import generate_audio, translate_text
from backend.services.weather_service import get_weather
from database.db import get_recent_history, log_query_history


async def unified_advisory(request: Request) -> JSONResponse:
    """Route a general farming question to Weather, Schemes, Crop guidance, or General help."""
    payload, err = await parse_json_body(request, AdvisoryRequest)
    if err:
        return err

    query = payload.query.strip()
    english_query = query
    if payload.language == "ಕನ್ನಡ":
        english_query, _ = translate_text(query, source="kn", target="en")

    intent = detect_intent(english_query)
    data = {"intent": intent}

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
            data["scheme"] = scheme
            reply_en = format_scheme(scheme, "English")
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

    if payload.language == "ಕನ್ನಡ":
        display_text, ok = translate_text(reply_en, source="en", target="kn")
        lang_code = "kn" if ok else "en"
    else:
        display_text = reply_en
        lang_code = "en"

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(display_text, lang_code, "advisory_report.mp3")
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history("advisory", query, payload.language, f"intent={intent}")
    except Exception:
        pass

    resp = StandardResponse(
        success=True,
        message=display_text,
        data=data,
        audio_filename=audio_filename,
        audio_url=audio_url,
    )
    return JSONResponse(resp.model_dump())


async def recent_history(request: Request) -> JSONResponse:
    """Return recent farmer queries logged in SQLite."""
    try:
        limit = int(request.query_params.get("limit", "10"))
    except ValueError:
        limit = 10
    limit = max(1, min(limit, 50))
    return JSONResponse({"history": get_recent_history(limit=limit)})


routes = [
    Route("/api/advisory", unified_advisory, methods=["POST"]),
    Route("/api/advisory/history", recent_history, methods=["GET"]),
]
