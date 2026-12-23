"""Government scheme lookup service backed by SQLite and official links."""

import json
import re
from typing import Any, Dict, List, Optional
import unicodedata

from backend.config import SCHEMES_DATA_PATH
from database.db import get_all_schemes_from_db
from database.seed_schemes import seed_schemes_if_empty

LIVE_SCHEME_PORTAL = "https://www.myscheme.gov.in/"

LIVE_PORTAL_NOTE = (
    "Live official scheme discovery is available through myScheme. "
    "The portal combines Central and State/UT schemes and provides scheme "
    "details, eligibility and application navigation."
)


def _normalize(text: str) -> str:
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKC", str(text)).lower().strip()
    normalized = re.sub(r"[^a-z0-9\s-]", " ", normalized)
    return re.sub(r"\s+", " ", normalized)


def get_all_schemes() -> List[Dict[str, Any]]:
    """Return the verified farmer scheme catalog from SQLite (or JSON fallback)."""
    try:
        seed_schemes_if_empty()
        schemes = get_all_schemes_from_db()
        if schemes:
            return schemes
    except Exception:
        pass

    if SCHEMES_DATA_PATH.exists():
        return json.loads(SCHEMES_DATA_PATH.read_text(encoding="utf-8"))
    return []


def get_scheme_info(query: str) -> Optional[Dict[str, Any]]:
    """Find a matching scheme from a farmer's natural-language query."""
    q = _normalize(query)
    if not q:
        return None

    catalog = get_all_schemes()

    # Exact or substring alias/name match first
    for scheme in catalog:
        names = [scheme["name"]] + scheme.get("aliases", [])
        for name in names:
            n = _normalize(name)
            if q == n or (n and n in q):
                return scheme

    # Word overlap match for natural queries
    best = None
    best_score = 0
    q_words = set(q.split())
    for scheme in catalog:
        for name in [scheme["name"]] + scheme.get("aliases", []):
            words = set(_normalize(name).split())
            score = len(words & q_words)
            if score > best_score:
                best = scheme
                best_score = score

    return best if best_score >= 2 else None


def format_scheme(scheme: Optional[Dict[str, Any]], language: str = "English") -> Optional[str]:
    """Format a scheme record into readable English text."""
    if not scheme:
        return None

    return (
        f"🏛 Scheme: {scheme['name']}\n\n"
        f"💰 Benefit: {scheme['benefit']}\n\n"
        f"👨‍🌾 Eligibility: {scheme['eligibility']}\n\n"
        f"🔗 Official details / application: {scheme['url']}"
    )


def get_live_portal_url() -> str:
    """Return the official live scheme-discovery portal URL."""
    return LIVE_SCHEME_PORTAL


def get_live_portal_note(language: str = "English") -> str:
    """Return portal note in English or Kannada."""
    if language == "ಕನ್ನಡ":
        return (
            "ಲೈವ್ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ನೋಡಲು ಅಧಿಕೃತ myScheme ಪೋರ್ಟಲ್ ಬಳಸಿ. "
            "ಇದು ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ/ಕೇಂದ್ರಾಡಳಿತ ಪ್ರದೇಶಗಳ ಯೋಜನೆಗಳನ್ನು ಒಳಗೊಂಡಿದೆ."
        )
    return LIVE_PORTAL_NOTE
