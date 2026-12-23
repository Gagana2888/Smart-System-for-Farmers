"""Centralized backend configuration and file paths."""

import os
from pathlib import Path
import tomllib
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env from project root if present
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
SCHEMES_DATA_PATH = DATA_DIR / "schemes.json"
DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(DATA_DIR / "farming_app.db"))
)
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = PROJECT_ROOT / DATABASE_PATH

ML_MODELS_DIR = PROJECT_ROOT / "ml" / "models"
CROP_MODEL_PATH = ML_MODELS_DIR / "crop_model.pkl"
YOLO_MODEL_PATH = ML_MODELS_DIR / "yolo11n.pt"

ASSETS_DIR = PROJECT_ROOT / "assets"
AUDIO_DIR = ASSETS_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))


def get_openweather_api_key() -> str | None:
    """Read OpenWeather API key from environment or fallback .streamlit/secrets.toml."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if api_key and api_key != "your_openweathermap_api_key_here":
        return api_key

    secrets_path = PROJECT_ROOT / ".streamlit" / "secrets.toml"
    if secrets_path.exists():
        try:
            with open(secrets_path, "rb") as f:
                secrets = tomllib.load(f)
            key = secrets.get("openweathermap", {}).get("api_key")
            if key:
                return str(key)
        except Exception:
            return None

    return None
