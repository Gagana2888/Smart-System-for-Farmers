"""HTTP client for communicating with the Starlette backend."""

import os
from typing import Any, Dict, Optional, Tuple, Union
import requests

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
DEFAULT_TIMEOUT: Tuple[float, float] = (2.0, 12.0)


def _handle_request(
    method: str,
    path: str,
    timeout: Union[float, Tuple[float, float]] = DEFAULT_TIMEOUT,
    **kwargs,
) -> Dict[str, Any]:
    """Send an HTTP request to the backend and return parsed JSON or a friendly error."""
    url = f"{BACKEND_URL}{path}"
    try:
        response = requests.request(method, url, timeout=timeout, **kwargs)
        if response.status_code == 204:
            return {"success": True, "empty": True}

        try:
            data = response.json()
        except ValueError:
            snippet = response.text.strip()[:200]
            return {
                "success": False,
                "message": (
                    f"❌ Backend returned HTTP {response.status_code}"
                    + (f": {snippet}" if snippet else "")
                ),
            }

        if response.status_code >= 400:
            detail = data.get("detail") or data.get("message") or f"HTTP {response.status_code}"
            errors = data.get("errors")
            if errors and isinstance(errors, list):
                detail = f"{detail} ({errors[0]})"
            return {"success": False, "message": f"❌ Backend error: {detail}"}
        return data
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "backend_offline": True,
            "message": (
                "❌ Cannot connect to the backend server. "
                "Start Starlette first with: py -m uvicorn backend.main:app --reload --port 8000"
            ),
        }
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "timeout": True,
            "message": "❌ Backend request timed out. Please try again.",
        }
    except Exception as exc:
        return {"success": False, "message": f"❌ Request failed: {exc}"}


def check_backend_health(timeout: float = 1.0) -> bool:
    """Return True if the Starlette backend is reachable."""
    try:
        res = requests.get(f"{BACKEND_URL}/health", timeout=timeout)
        return res.status_code == 200
    except Exception:
        return False


def query_weather(query: str, language: str) -> Dict[str, Any]:
    return _handle_request(
        "POST",
        "/api/weather/query",
        json={"query": query, "language": language, "include_audio": True},
    )


def recommend_crop(
    city: str, soil_type: str, N: float, P: float, K: float, ph: float, language: str
) -> Dict[str, Any]:
    return _handle_request(
        "POST",
        "/api/crop/recommend",
        json={
            "city": city,
            "soil_type": soil_type,
            "N": N,
            "P": P,
            "K": K,
            "ph": ph,
            "language": language,
            "include_audio": True,
        },
    )


def list_schemes(language: str) -> Dict[str, Any]:
    return _handle_request("GET", "/api/schemes", params={"language": language})


def search_scheme(query: str, language: str) -> Dict[str, Any]:
    return _handle_request(
        "POST",
        "/api/schemes/search",
        json={"query": query, "language": language, "include_audio": True},
    )


def ask_advisory(query: str, language: str) -> Dict[str, Any]:
    return _handle_request(
        "POST",
        "/api/advisory",
        json={"query": query, "language": language, "include_audio": True},
    )


def get_query_history(limit: int = 10) -> Dict[str, Any]:
    return _handle_request("GET", "/api/advisory/history", params={"limit": limit})


def get_kiosk_status() -> Dict[str, Any]:
    return _handle_request("GET", "/api/kiosk/status", timeout=(1.0, 2.0))


def get_kiosk_frame_bytes() -> Optional[bytes]:
    try:
        res = requests.get(f"{BACKEND_URL}/api/kiosk/frame", timeout=(1.0, 2.0))
        if res.status_code == 200:
            return res.content
        return None
    except Exception:
        return None


def get_welcome_audio_url(language: str) -> Optional[str]:
    res = _handle_request(
        "POST",
        "/api/kiosk/welcome-audio",
        params={"language": language},
        timeout=(1.5, 6.0),
    )
    return res.get("audio_url")


def fetch_audio_bytes(audio_url: str) -> Optional[bytes]:
    if not audio_url:
        return None
    try:
        res = requests.get(f"{BACKEND_URL}{audio_url}", timeout=(1.5, 6.0))
        if res.status_code == 200:
            return res.content
        return None
    except Exception:
        return None
