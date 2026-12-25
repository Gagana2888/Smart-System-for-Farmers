"""Multimodal Camera + Voice Crop Doctor API endpoint."""

import logging
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import VisionAnalyzeRequest
from backend.services.speech_service import (
    clean_text_for_tts,
    ensure_no_crop_audio,
    generate_audio,
    get_lang_code,
    translate_text,
    translate_to_english,
)
from backend.services.vision_service import analyze_camera_frame
from database.db import log_query_history

logger = logging.getLogger(__name__)


def _handle_vision_analyze(payload: VisionAnalyzeRequest) -> tuple[dict, int]:
    query_original = payload.query.strip()
    query_english = query_original
    if query_original:
        query_english, _ = translate_to_english(query_original, payload.language)

    try:
        analysis = analyze_camera_frame(payload.image_base64, query_english)
    except OverflowError as exc:
        return (
            {
                "success": False,
                "message": str(exc),
                "errors": [str(exc)],
            },
            413,
        )
    except ValueError as exc:
        return (
            {
                "success": False,
                "message": str(exc),
                "errors": [str(exc)],
            },
            400,
        )
    except Exception as exc:
        logger.exception("Unexpected vision analysis error: %s", exc)
        msg = f"Unable to analyze camera snapshot: {exc}"
        return (
            {
                "success": False,
                "message": msg,
                "errors": [msg],
            },
            500,
        )

    crop_detected = bool(analysis.get("crop_detected"))
    confidence = float(analysis.get("confidence", 0.0)) if crop_detected else 0.0
    advice_en = analysis["advice_en"]
    target_lang = get_lang_code(payload.language)

    if not crop_detected:
        msg_en = analysis.get("message_en") or advice_en
        if target_lang != "en":
            localized_msg, ok = translate_text(msg_en, source="en", target=target_lang)
            message_out = localized_msg if ok else msg_en
        else:
            message_out = msg_en

        try:
            log_query_history(
                "vision",
                query_original or "[camera snapshot scan]",
                payload.language,
                "no_crop_detected",
            )
        except Exception as exc:
            logger.warning("Failed to log vision query history: %s", exc)

        audio_filename = None
        audio_url = None
        if payload.include_audio:
            audio_filename = ensure_no_crop_audio(
                language=payload.language,
                localized_text=message_out,
            )
            if audio_filename:
                audio_url = f"/api/audio/{audio_filename}"

        # Speak only the short 'No crop detected' neural prompt — never fake percentages or disease advice
        return (
            {
                "success": True,
                "crop_detected": False,
                "confidence": 0,
                "message": message_out,
                "query_original": query_original,
                "query_english": query_english,
                "detected_objects": analysis["detected_objects"],
                "leaf_health": None,
                "advice_en": msg_en,
                "advice_translated": message_out,
                "audio_filename": audio_filename,
                "audio_url": audio_url,
                "language": payload.language,
                "analysis_source": analysis.get("analysis_source"),
                "analysis_source_label": analysis.get("analysis_source_label"),
                "external_provider": analysis["external_provider"],
            },
            200,
        )

    advice_en_for_tts = clean_text_for_tts(advice_en)
    if target_lang != "en":
        advice_translated, ok = translate_text(
            advice_en, source="en", target=target_lang
        )
        tts_source = advice_en_for_tts or advice_en
        spoken_translated, tts_ok = translate_text(
            tts_source, source="en", target=target_lang
        )
        tts_code = target_lang if (ok and tts_ok) else "en"
        tts_payload = spoken_translated if tts_ok else tts_source
    else:
        advice_translated = advice_en
        tts_code = "en"
        tts_payload = advice_en_for_tts or advice_en

    audio_filename = None
    audio_url = None
    if payload.include_audio:
        audio_filename = generate_audio(
            tts_payload, tts_code, "vision_report.mp3", unique=True
        )
        if audio_filename:
            audio_url = f"/api/audio/{audio_filename}"

    try:
        condition = (analysis.get("leaf_health") or {}).get("condition", "crop_detected")
        summary = f"condition={condition}, confidence={confidence}"
        log_query_history(
            "vision",
            query_original or "[camera snapshot scan]",
            payload.language,
            summary,
        )
    except Exception as exc:
        logger.warning("Failed to log vision query history: %s", exc)

    return (
        {
            "success": True,
            "crop_detected": True,
            "confidence": confidence,
            "message": advice_translated,
            "query_original": query_original,
            "query_english": query_english,
            "detected_objects": analysis["detected_objects"],
            "leaf_health": analysis["leaf_health"],
            "advice_en": advice_en,
            "advice_translated": advice_translated,
            "audio_filename": audio_filename,
            "audio_url": audio_url,
            "language": payload.language,
            "analysis_source": analysis.get("analysis_source"),
            "analysis_source_label": analysis.get("analysis_source_label"),
            "external_provider": analysis["external_provider"],
        },
        200,
    )


async def vision_analyze(request: Request) -> JSONResponse:
    """Analyze a base64 crop/leaf snapshot + spoken query and reply in the target language."""
    payload, err = await parse_json_body(request, VisionAnalyzeRequest)
    if err:
        return err

    body, status_code = await run_in_threadpool(_handle_vision_analyze, payload)
    return JSONResponse(body, status_code=status_code)


routes = [
    Route("/api/vision/analyze", vision_analyze, methods=["POST"]),
]
