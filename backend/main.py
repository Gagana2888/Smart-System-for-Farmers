"""Backend API application entry point powered by Starlette and Uvicorn."""

from contextlib import asynccontextmanager
import logging
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from backend.config import AUDIO_DIR, CORS_ORIGINS
from backend.routers import advisory, crop, kiosk, schemes, vision, weather
from backend.services.speech_service import ensure_welcome_audio
from backend.services.vision_service import shutdown_detector
from database.db import init_db
from database.seed_schemes import seed_schemes

logger = logging.getLogger(__name__)


def _startup_tasks() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    try:
        init_db()
        seed_schemes()
    except Exception as exc:
        logger.warning("Failed to initialize/seed schemes on startup: %s", exc)
    ensure_welcome_audio("English")
    ensure_welcome_audio("ಕನ್ನಡ")


@asynccontextmanager
async def lifespan(_app: Starlette):
    """Initialize SQLite tables, seed schemes, ensure audio directory, and clean up camera."""
    await run_in_threadpool(_startup_tasks)
    try:
        yield
    finally:
        await run_in_threadpool(shutdown_detector)


async def health_check(_request: Request) -> JSONResponse:
    """Simple health check endpoint for frontend and monitoring."""
    return JSONResponse({"status": "ok"})


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach baseline defensive HTTP security headers to every API response."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        return response


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Ensure every unexpected exception returns valid JSON rather than plain text."""
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        {
            "success": False,
            "error": str(exc),
            "detail": "Internal server error",
            "message": f"Internal server error: {exc}",
        },
        status_code=500,
    )


routes = [
    Route("/health", health_check, methods=["GET"]),
    *weather.routes,
    *crop.routes,
    *schemes.routes,
    *advisory.routes,
    *kiosk.routes,
    *vision.routes,
    Mount("/api/audio", app=StaticFiles(directory=str(AUDIO_DIR)), name="audio"),
]

middleware = [
    Middleware(SecurityHeadersMiddleware),
    Middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    ),
]

app = Starlette(
    routes=routes,
    middleware=middleware,
    lifespan=lifespan,
    exception_handlers={Exception: global_exception_handler},
)
