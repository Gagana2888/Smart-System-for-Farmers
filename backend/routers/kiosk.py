"""Kiosk person-detection camera and greeting endpoints."""

from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from backend.services.speech_service import ensure_welcome_audio
from backend.services.vision_service import get_detector


async def kiosk_status(_request: Request) -> JSONResponse:
    """Return current YOLO person-detection status."""
    detector = get_detector()
    return JSONResponse(detector.get_status())


async def kiosk_frame(_request: Request) -> Response:
    """Return the latest annotated webcam frame as JPEG bytes."""
    detector = get_detector()
    frame_bytes = detector.get_frame_jpeg()
    if frame_bytes is None:
        return Response(status_code=204)
    return Response(content=frame_bytes, media_type="image/jpeg")


async def kiosk_welcome_audio(request: Request) -> JSONResponse:
    """Ensure the welcome greeting MP3 exists and return its static audio URL."""
    language = request.query_params.get("language", "English")
    filename = ensure_welcome_audio(language)
    return JSONResponse(
        {
            "audio_filename": filename,
            "audio_url": f"/api/audio/{filename}" if filename else None,
        }
    )


routes = [
    Route("/api/kiosk/status", kiosk_status, methods=["GET"]),
    Route("/api/kiosk/frame", kiosk_frame, methods=["GET"]),
    Route("/api/kiosk/welcome-audio", kiosk_welcome_audio, methods=["POST"]),
]
