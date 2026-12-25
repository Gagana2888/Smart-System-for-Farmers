"""Government schemes API endpoints."""

import logging
from starlette.concurrency import run_in_threadpool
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
    get_localized_scheme,
    get_scheme_info,
)
from backend.services.speech_service import (
    generate_audio,
    get_lang_code,
    translate_text,
    translate_to_english,
)
from database.db import log_query_history

logger = logging.getLogger(__name__)


def _handle_list_schemes(language: str) -> dict:
    try:
        schemes = get_all_schemes(language)
    except Exception as exc:
        logger.warning("List schemes failed, falling back to empty list: %s", exc)
        schemes = []
    return {
        "success": True,
        "schemes": schemes,
        "live_portal_url": get_live_portal_url(),
        "live_portal_note": get_live_portal_note(language),
    }


def _handle_search_scheme(payload: SchemeSearchRequest) -> dict:
    query = payload.query.strip()
    try:
        english_query, _ = translate_to_english(query, payload.language)
        scheme = get_scheme_info(english_query)
    except Exception as exc:
        logger.exception("Scheme search error: %s", exc)
        return StandardResponse(
            success=False,
            message=f"Unable to search schemes: {exc}",
            errors=[str(exc)],
        ).model_dump()
    if not scheme:
        return StandardResponse(
            success=False,
            message="scheme_not_found",
            errors=["No matching verified scheme found."],
        ).model_dump()

    localized = get_localized_scheme(scheme, payload.language)
    target_lang = get_lang_code(payload.language)
    if target_lang not in ("en", "kn"):
        display_text, ok = translate_text(
            format_scheme(scheme, "English"), source="en", target=target_lang
        )
        lang_code = target_lang if ok else "en"
    else:
        display_text = format_scheme(scheme, payload.language)
        lang_code = target_lang

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(
            display_text, lang_code, "scheme_report.mp3", unique=True
        )
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history("schemes", query, payload.language, scheme["name"])
    except Exception as exc:
        logger.warning("Failed to log scheme query history: %s", exc)

    return StandardResponse(
        success=True,
        message=display_text,
        data={"scheme": localized},
        audio_filename=audio_filename,
        audio_url=audio_url,
    ).model_dump()


async def list_schemes(request: Request) -> JSONResponse:
    """Return all verified schemes plus official myScheme portal metadata."""
    language = request.query_params.get("language", "English")
    data = await run_in_threadpool(_handle_list_schemes, language)
    return JSONResponse(data)


async def search_scheme(request: Request) -> JSONResponse:
    """Search for a government scheme from a farmer query."""
    payload, err = await parse_json_body(request, SchemeSearchRequest)
    if err:
        return err

    result = await run_in_threadpool(_handle_search_scheme, payload)
    return JSONResponse(result)


routes = [
    Route("/api/schemes", list_schemes, methods=["GET"]),
    Route("/api/schemes/search", search_scheme, methods=["POST"]),
]
