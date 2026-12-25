"""Kiosk person-detection camera and greeting endpoints."""

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from backend.routers.helpers import parse_json_body
from backend.schemas import VisionAnalyzeRequest
from backend.services.speech_service import (
    ensure_camera_greeting_audio,
    ensure_welcome_audio,
)
from backend.services.vision_service import _decode_base64_image, get_detector


def _get_status() -> dict:
    return get_detector().get_status()


def _start_camera() -> dict:
    return get_detector().start()


def _stop_camera() -> dict:
    return get_detector().stop()


def _get_frame() -> bytes | None:
    return get_detector().get_frame_jpeg()


async def kiosk_status(_request: Request) -> JSONResponse:
    """Return current YOLO person-detection status without auto-locking the webcam."""
    status = await run_in_threadpool(_get_status)
    return JSONResponse(status)


async def kiosk_start(_request: Request) -> JSONResponse:
    """Explicitly start webcam capture and YOLO11n person detection."""
    status = await run_in_threadpool(_start_camera)
    return JSONResponse(status)


async def kiosk_stop(_request: Request) -> JSONResponse:
    """Stop webcam capture and release the camera device."""
    status = await run_in_threadpool(_stop_camera)
    return JSONResponse(status)


async def kiosk_frame(_request: Request) -> Response:
    """Return the latest annotated webcam frame as JPEG bytes."""
    frame_bytes = await run_in_threadpool(_get_frame)
    if frame_bytes is None:
        return Response(status_code=204)
    return Response(content=frame_bytes, media_type="image/jpeg")


async def kiosk_welcome_audio(request: Request) -> JSONResponse:
    """Ensure the welcome greeting MP3 exists and return its static audio URL."""
    language = request.query_params.get("language", "English")
    filename = await run_in_threadpool(ensure_welcome_audio, language)
    return JSONResponse(
        {
            "audio_filename": filename,
            "audio_url": f"/api/audio/{filename}" if filename else None,
        }
    )


async def kiosk_greeting_audio(request: Request) -> JSONResponse:
    """Ensure the neural edge-tts camera greeting MP3 exists and return its audio URL."""
    language = request.query_params.get("language", "English")
    filename = await run_in_threadpool(ensure_camera_greeting_audio, language)
    return JSONResponse(
        {
            "audio_filename": filename,
            "audio_url": f"/api/audio/{filename}" if filename else None,
        }
    )


def _detect_person_from_b64(image_base64: str) -> dict:
    frame = _decode_base64_image(image_base64)
    return get_detector().inspect_snapshot_person(frame)


async def kiosk_detect_frame(request: Request) -> JSONResponse:
    """Detect if a person entered a browser-captured webcam frame with greeting cooldown."""
    payload, err = await parse_json_body(request, VisionAnalyzeRequest)
    if err:
        return err
    if not payload.image_base64:
        return JSONResponse({"person_detected": False, "should_greet": False})
    try:
        res = await run_in_threadpool(_detect_person_from_b64, payload.image_base64)
        return JSONResponse(res)
    except (ValueError, OverflowError) as exc:
        return JSONResponse({"person_detected": False, "should_greet": False, "error": str(exc)}, status_code=400)


routes = [
    Route("/api/kiosk/status", kiosk_status, methods=["GET"]),
    Route("/api/kiosk/start", kiosk_start, methods=["POST"]),
    Route("/api/kiosk/stop", kiosk_stop, methods=["POST"]),
    Route("/api/kiosk/frame", kiosk_frame, methods=["GET"]),
    Route("/api/kiosk/welcome-audio", kiosk_welcome_audio, methods=["POST"]),
    Route("/api/kiosk/greeting-audio", kiosk_greeting_audio, methods=["POST"]),
    Route("/api/kiosk/detect-frame", kiosk_detect_frame, methods=["POST"]),
]
