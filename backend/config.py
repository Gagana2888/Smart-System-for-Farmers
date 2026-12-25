"""Centralized backend configuration and file paths."""

import logging
import os
from pathlib import Path
import tomllib
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env from project root if present
load_dotenv(PROJECT_ROOT / ".env")


def _get_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError:
        logger.warning("Invalid integer for %s=%r; falling back to %d", name, raw, default)
        return default


DATA_DIR = PROJECT_ROOT / "data"
SCHEMES_DATA_PATH = DATA_DIR / "schemes.json"
DEFAULT_DATABASE_PATH = Path(__file__).resolve().parents[1] / "database" / "farming_app.db"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DEFAULT_DATABASE_PATH)))
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = PROJECT_ROOT / DATABASE_PATH

ML_MODELS_DIR = PROJECT_ROOT / "ml" / "models"
CROP_MODEL_PATH = ML_MODELS_DIR / "crop_model.pkl"
YOLO_MODEL_PATH = ML_MODELS_DIR / "yolo11n.pt"

ASSETS_DIR = PROJECT_ROOT / "assets"
AUDIO_DIR = ASSETS_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
CAMERA_INDEX = _get_int_env("CAMERA_INDEX", 0)
VISION_MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB decoded image cap

_raw_cors = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8501,http://127.0.0.1:8501",
)
CORS_ORIGINS = [origin.strip() for origin in _raw_cors.split(",") if origin.strip()]


def get_optional_vision_api_key() -> tuple[str | None, str | None]:
    """Return (provider_name, api_key) if an external plant/vision API key is configured."""
    for provider, env_var in (
        ("gemini", "GEMINI_API_KEY"),
        ("plant_id", "PLANT_ID_API_KEY"),
    ):
        val = os.getenv(env_var)
        if val and val.strip() and not val.strip().startswith("your_"):
            return provider, val.strip()
    return None, None


def get_openweather_api_key() -> str | None:
    """Read OpenWeather API key from environment or fallback .streamlit/secrets.toml."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if api_key and api_key.strip() and api_key.strip() != "your_openweathermap_api_key_here":
        return api_key.strip()

    secrets_path = PROJECT_ROOT / ".streamlit" / "secrets.toml"
    if secrets_path.exists():
        try:
            with open(secrets_path, "rb") as f:
                secrets = tomllib.load(f)
            key = secrets.get("openweathermap", {}).get("api_key")
            if key and str(key).strip():
                return str(key).strip()
        except Exception as exc:
            logger.warning("Failed to read %s: %s", secrets_path, exc)
            return None

    return None
