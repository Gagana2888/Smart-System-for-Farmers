"""Kiosk person-detection camera and greeting endpoints."""

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from backend.services.speech_service import ensure_welcome_audio
from backend.services.vision_service import get_detector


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


routes = [
    Route("/api/kiosk/status", kiosk_status, methods=["GET"]),
    Route("/api/kiosk/start", kiosk_start, methods=["POST"]),
    Route("/api/kiosk/stop", kiosk_stop, methods=["POST"]),
    Route("/api/kiosk/frame", kiosk_frame, methods=["GET"]),
    Route("/api/kiosk/welcome-audio", kiosk_welcome_audio, methods=["POST"]),
]
