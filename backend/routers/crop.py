"""Crop recommendation API endpoints."""

import logging
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import CropRecommendRequest, StandardResponse
from backend.services.crop_service import recommend_crop
from backend.services.speech_service import generate_audio, get_lang_code
from database.db import log_query_history

logger = logging.getLogger(__name__)


def _handle_crop_recommend(payload: CropRecommendRequest) -> tuple[dict, int]:
    try:
        result = recommend_crop(
            city=payload.city.strip(),
            state=payload.state.strip(),
            soil_type=payload.soil_type,
            season=payload.season,
            mode=payload.mode,
            N=payload.N,
            P=payload.P,
            K=payload.K,
            ph=payload.ph,
            language=payload.language,
            temperature=payload.temperature,
            humidity=payload.humidity,
            rainfall=payload.rainfall,
        )
    except FileNotFoundError as exc:
        logger.error("Crop model missing: %s", exc)
        return (
            StandardResponse(
                success=False,
                message=str(exc),
                errors=[str(exc)],
            ).model_dump(),
            503,
        )
    except Exception as exc:
        logger.exception("Unexpected error in crop recommendation: %s", exc)
        error_msg = f"❌ Unable to generate crop recommendation: {exc}"
        return (
            StandardResponse(
                success=False,
                message=error_msg,
                errors=[error_msg],
            ).model_dump(),
            500,
        )

    if not result.get("success"):
        error_msg = result.get("error", "❌ Unable to recommend crop.")
        return (
            StandardResponse(
                success=False,
                message=error_msg,
                errors=[error_msg],
            ).model_dump(),
            200,
        )

    display_text = result["formatted_text"]
    lang_code = get_lang_code(payload.language)

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(
            display_text, lang_code, "crop_report.mp3", unique=True
        )
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history(
            "crop",
            f"{payload.city} | {payload.soil_type} | N={payload.N},P={payload.P},K={payload.K},pH={payload.ph}",
            payload.language,
            result["recommended_crop"],
        )
    except Exception as exc:
        logger.warning("Failed to log crop query history: %s", exc)

    response_body = StandardResponse(
        success=True,
        message=display_text,
        data=result,
        audio_filename=audio_filename,
        audio_url=audio_url,
    ).model_dump()
    response_body["top_crops"] = result["top_crops"]
    response_body["weather_note"] = result.get("weather_note", "")
    return (response_body, 200)


async def recommend_crop_endpoint(request: Request) -> JSONResponse:
    """Recommend the best crop from soil nutrients, soil type, and city weather."""
    payload, err = await parse_json_body(request, CropRecommendRequest)
    if err:
        return err

    body, status_code = await run_in_threadpool(_handle_crop_recommend, payload)
    return JSONResponse(body, status_code=status_code)


routes = [
    Route("/api/crop/recommend", recommend_crop_endpoint, methods=["POST"]),
]
