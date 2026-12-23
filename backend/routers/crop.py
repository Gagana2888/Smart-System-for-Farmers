"""Crop recommendation API endpoints."""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import CropRecommendRequest, StandardResponse
from backend.services.crop_service import recommend_crop
from backend.services.speech_service import generate_audio
from database.db import log_query_history


async def recommend_crop_endpoint(request: Request) -> JSONResponse:
    """Recommend the best crop from soil nutrients, soil type, and city weather."""
    payload, err = await parse_json_body(request, CropRecommendRequest)
    if err:
        return err

    result = recommend_crop(
        city=payload.city.strip(),
        soil_type=payload.soil_type,
        N=payload.N,
        P=payload.P,
        K=payload.K,
        ph=payload.ph,
        language=payload.language,
    )

    if not result.get("success"):
        error_msg = result.get("error", "❌ Unable to recommend crop.")
        resp = StandardResponse(
            success=False,
            message=error_msg,
            errors=[error_msg],
        )
        return JSONResponse(resp.model_dump())

    display_text = result["formatted_text"]
    lang_code = "kn" if payload.language == "ಕನ್ನಡ" else "en"

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(display_text, lang_code, "crop_report.mp3")
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        log_query_history(
            "crop",
            f"{payload.city} | {payload.soil_type} | N={payload.N},P={payload.P},K={payload.K},pH={payload.ph}",
            payload.language,
            result["recommended_crop"],
        )
    except Exception:
        pass

    resp = StandardResponse(
        success=True,
        message=display_text,
        data=result,
        audio_filename=audio_filename,
        audio_url=audio_url,
    )
    return JSONResponse(resp.model_dump())


routes = [
    Route("/api/crop/recommend", recommend_crop_endpoint, methods=["POST"]),
]
