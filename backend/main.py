"""Backend API application entry point powered by Starlette and Uvicorn."""

from contextlib import asynccontextmanager
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from backend.config import AUDIO_DIR
from backend.routers import advisory, crop, kiosk, schemes, weather
from backend.services.speech_service import ensure_welcome_audio
from database.seed_schemes import seed_schemes_if_empty


@asynccontextmanager
async def lifespan(_app: Starlette):
    """Initialize SQLite tables, seed schemes, and ensure audio directory exists."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    seed_schemes_if_empty()
    ensure_welcome_audio("English")
    ensure_welcome_audio("ಕನ್ನಡ")
    yield


async def health_check(_request: Request) -> JSONResponse:
    """Simple health check endpoint for frontend and monitoring."""
    return JSONResponse({"status": "ok"})


routes = [
    Route("/health", health_check, methods=["GET"]),
    *weather.routes,
    *crop.routes,
    *schemes.routes,
    *advisory.routes,
    *kiosk.routes,
    Mount("/api/audio", app=StaticFiles(directory=str(AUDIO_DIR)), name="audio"),
]

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(routes=routes, middleware=middleware, lifespan=lifespan)
