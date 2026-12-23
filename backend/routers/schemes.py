"""Government schemes API endpoints."""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import SchemeSearchRequest, StandardResponse
from backend.services.scheme_service import (
    format_scheme,
    get_all_schemes,
    get_live_portal_note,
    get_live_portal_url,
    get_scheme_info,
)
from backend.services.speech_service import generate_audio, translate_text
from database.db import log_query_history


async def list_schemes(request: Request) -> JSONResponse:
    """Return all verified schemes plus official myScheme portal metadata."""
    language = request.query_params.get("language", "English")
    return JSONResponse(
        {
            "schemes": get_all_schemes(),
            "live_portal_url": get_live_portal_url(),
            "live_portal_note": get_live_portal_note(language),
        }
    )


async def search_scheme(request: Request) -> JSONResponse:
    """Search for a government scheme from a farmer query."""
    payload, err = await parse_json_body(request, SchemeSearchRequest)
    if err:
        return err

    query = payload.query.strip()
    english_query = query
    if payload.language == "ಕನ್ನಡ":
        english_query, _ = translate_text(query, source="kn", target="en")

    scheme = get_scheme_info(english_query)
    if not scheme:
        resp = StandardResponse(
            success=False,
            message="scheme_not_found",
            errors=["No matching verified scheme found."],
        )
        return JSONResponse(resp.model_dump())

    formatted_en = format_scheme(scheme, "English")
    if payload.language == "ಕನ್ನಡ":
        translated_text, ok = translate_text(formatted_en, source="en", target="kn")
        display_text = translated_text
        lang_code = "kn" if ok else "en"
    else:
        display_text = formatted_en
        lang_code = "en"

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(display_text, lang_code, "scheme_report.mp3")
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history("schemes", query, payload.language, scheme["name"])
    except Exception:
        pass

    resp = StandardResponse(
        success=True,
        message=display_text,
        data={"scheme": scheme},
        audio_filename=audio_filename,
        audio_url=audio_url,
    )
    return JSONResponse(resp.model_dump())


routes = [
    Route("/api/schemes", list_schemes, methods=["GET"]),
    Route("/api/schemes/search", search_scheme, methods=["POST"]),
]
