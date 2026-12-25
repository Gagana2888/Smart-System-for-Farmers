"""Government scheme lookup service backed by SQLite, Kannada catalog, and official links."""

import json
import logging
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
import unicodedata

from database.db import get_all_schemes_from_db
from database.seed_schemes import seed_schemes

SCHEMES_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "schemes.json"

logger = logging.getLogger(__name__)

LIVE_SCHEME_PORTAL = "https://www.myscheme.gov.in/"

LIVE_PORTAL_NOTE = (
    "Live official scheme discovery is available through myScheme. "
    "The portal combines Central and State/UT schemes and provides scheme "
    "details, eligibility and application navigation."
)

SCHEME_TRANSLATIONS_KN = {
    "PM-KISAN Samman Nidhi": {
        "name": "ಪಿಎಂ-ಕಿಸಾನ್ ಸಮ್ಮಾನ್ ನಿಧಿ (PM-KISAN)",
        "benefit": "ಅರ್ಹ ಭೂಮಾಲೀಕ ರೈತ ಕುಟುಂಬಗಳಿಗೆ ಯೋಜನೆಯ ನಿಯಮಗಳಿಗೆ ಒಳಪಟ್ಟು ವರ್ಷಕ್ಕೆ ₹6,000 ಅನ್ನು ಮೂರು ಸಮಾನ ಕಂತುಗಳಲ್ಲಿ ನೀಡಲಾಗುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ಭೂಮಾಲೀಕ ರೈತ ಕುಟುಂಬಗಳು.",
    },
    "Pradhan Mantri Fasal Bima Yojana (PMFBY)": {
        "name": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಫಸಲ್ ಬೀಮಾ ಯೋಜನೆ (PMFBY)",
        "benefit": "ಪ್ರಕೃತಿ ವಿಕೋಪಗಳು, ಕೀಟಗಳು ಮತ್ತು ರೋಗಗಳಿಂದ ಉಂಟಾಗುವ ಬೆಳೆ ನಷ್ಟಕ್ಕೆ ಬೆಳೆ ವಿಮೆ ರಕ್ಷಣೆಯನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "ಅಧಿಸೂಚಿತ ಪ್ರದೇಶಗಳಲ್ಲಿ ಅಧಿಸೂಚಿತ ಬೆಳೆಗಳನ್ನು ಬೆಳೆಯುವ ರೈತರು.",
    },
    "Kisan Credit Card (KCC)": {
        "name": "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ (KCC)",
        "benefit": "ಕೃಷಿ ಮತ್ತು ಸಂಬಂಧಿತ ಅಗತ್ಯಗಳಿಗಾಗಿ ಭಾಗವಹಿಸುವ ಬ್ಯಾಂಕ್‌ಗಳ ಮೂಲಕ ಸಮಯೋಚಿತ ಕೃಷಿ ಸಾಲವನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "KCC ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು ಬ್ಯಾಂಕ್‌ಗಳ ಮೂಲಕ ಅರ್ಜಿ ಸಲ್ಲಿಸಬಹುದು.",
    },
    "PM-KUSUM": {
        "name": "ಪಿಎಂ-ಕುಸುಮ್ ಯೋಜನೆ (PM-KUSUM)",
        "benefit": "ಕೃಷಿಗಾಗಿ ಸೌರ ಪಂಪ್‌ಗಳು ಸೇರಿದಂತೆ ಸೌರಶಕ್ತಿ ವ್ಯವಸ್ಥೆಗಳ ಅಳವಡಿಕೆಗೆ ನೆರವು ನೀಡುತ್ತದೆ.",
        "eligibility": "PM-KUSUM ಘಟಕಗಳು ಮತ್ತು ರಾಜ್ಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು.",
    },
    "Soil Health & Fertility / Soil Health Card": {
        "name": "ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಯೋಜನೆ",
        "benefit": "ರೈತರು ಉತ್ತಮ ಪೋಷಕಾಂಶ ಮತ್ತು ಗೊಬ್ಬರ ನಿರ್ಧಾರಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳಲು ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ ಮತ್ತು ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆಯ ನಿಯಮಗಳ ಪ್ರಕಾರ ರೈತರು ಮಣ್ಣು ಪರೀಕ್ಷಾ ಸೇವೆಗಳನ್ನು ಪಡೆಯಬಹುದು.",
    },
    "Agriculture Infrastructure Fund (AIF)": {
        "name": "ಕೃಷಿ ಮೂಲಸೌಕರ್ಯ ನಿಧಿ (AIF)",
        "benefit": "ಕೃಷಿ ಮೂಲಸೌಕರ್ಯ ಮತ್ತು ಕೊಯ್ಲು ನಂತರದ ನಿರ್ವಹಣಾ ಯೋಜನೆಗಳಿಗೆ ಹಣಕಾಸು ನೆರವು ನೀಡುತ್ತದೆ.",
        "eligibility": "AIF ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ಫಲಾನುಭವಿಗಳು ಮತ್ತು ಯೋಜನೆಗಳು.",
    },
    "Paramparagat Krishi Vikas Yojana (PKVY)": {
        "name": "ಪರಂಪರಾಗತ ಕೃಷಿ ವಿಕಾಸ ಯೋಜನೆ (PKVY)",
        "benefit": "ಸಾವಯವ ಮತ್ತು ನೈಸರ್ಗಿಕ ಸಂಪನ್ಮೂಲ ಆಧಾರಿತ ಕೃಷಿಯನ್ನು ಉತ್ತೇಜಿಸಲು ಬೆಂಬಲ ನೀಡುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ಕ್ಲಸ್ಟರ್‌ಗಳ ಮೂಲಕ ಭಾಗವಹಿಸುವ ರೈತರು.",
    },
    "Per Drop More Crop (PDMC)": {
        "name": "ಪ್ರತಿ ಹನಿ ಹೆಚ್ಚು ಬೆಳೆ (PDMC)",
        "benefit": "ಹನಿ ನೀರಾವರಿ ಮತ್ತು ತುಂತುರು ನೀರಾವರಿ ಸೇರಿದಂತೆ ನೀರಿನ ದಕ್ಷ ಬಳಕೆಯನ್ನು ಉತ್ತೇಜಿಸುತ್ತದೆ.",
        "eligibility": "ರಾಜ್ಯ ಅನುಷ್ಠಾನ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು.",
    },
    "National Mission on Natural Farming (NMNF)": {
        "name": "ರಾಷ್ಟ್ರೀಯ ನೈಸರ್ಗಿಕ ಕೃಷಿ ಮಿಷನ್ (NMNF)",
        "benefit": "ನೈಸರ್ಗಿಕ ಕೃಷಿ ಪದ್ಧತಿಗಳನ್ನು ಉತ್ತೇಜಿಸುತ್ತದೆ ಮತ್ತು ರೈತರಿಗೆ ಬೆಂಬಲ ನೀಡುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆ ಮತ್ತು ರಾಜ್ಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು.",
    },
    "Pradhan Mantri Kisan Maandhan Yojana (PM-KMY)": {
        "name": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಕಿಸಾನ್ ಮಾನ್‌ಧನ್ ಯೋಜನೆ (PM-KMY)",
        "benefit": "ಅರ್ಹ ಸಣ್ಣ ಮತ್ತು ಅತಿ ಸಣ್ಣ ರೈತರಿಗೆ ಪಿಂಚಣಿ ಸೌಲಭ್ಯವನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "ನಿಗದಿತ ವಯಸ್ಸು ಮತ್ತು ಯೋಜನೆಯ ಷರತ್ತುಗಳನ್ನು ಪೂರೈಸುವ ಸಣ್ಣ ಮತ್ತು ಅತಿ ಸಣ್ಣ ರೈತರು.",
    },
}


def _normalize(text: str) -> str:
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKC", str(text)).lower().strip()
    normalized = re.sub(r"[^a-z0-9\s-]", " ", normalized)
    return re.sub(r"\s+", " ", normalized)


def get_localized_scheme(scheme: Optional[Dict[str, Any]], language: str = "English") -> Optional[Dict[str, Any]]:
    """Return a copy of the scheme localized in Kannada when available."""
    if not scheme:
        return None
    if language != "ಕನ್ನಡ":
        return scheme
    kn = SCHEME_TRANSLATIONS_KN.get(scheme["name"])
    if not kn:
        return scheme
    return {
        **scheme,
        "name": kn["name"],
        "benefit": kn["benefit"],
        "eligibility": kn["eligibility"],
    }


def get_all_schemes(language: str = "English") -> List[Dict[str, Any]]:
    """Return the verified farmer scheme catalog from SQLite (or JSON fallback)."""
    schemes: List[Dict[str, Any]] = []
    try:
        seed_schemes()
        schemes = get_all_schemes_from_db()
    except Exception as exc:
        logger.warning("SQLite scheme lookup failed, using JSON fallback: %s", exc)

    if not schemes and SCHEMES_DATA_PATH.exists():
        schemes = json.loads(SCHEMES_DATA_PATH.read_text(encoding="utf-8"))

    if language == "ಕನ್ನಡ":
        return [get_localized_scheme(s, language) for s in schemes]
    return schemes


def get_scheme_info(query: str) -> Optional[Dict[str, Any]]:
    """Find a matching scheme from a farmer's natural-language query."""
    q = _normalize(query)
    if not q:
        return None

    catalog = get_all_schemes("English")

    # Exact or word-boundary alias/name match first (prevents e.g. "waif" matching "aif")
    for scheme in catalog:
        names = [scheme["name"]] + scheme.get("aliases", [])
        for name in names:
            n = _normalize(name)
            if not n:
                continue
            if q == n or re.search(r"\b" + re.escape(n) + r"\b", q):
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
    """Format a scheme record into readable English or Kannada text."""
    if not scheme:
        return None

    localized = get_localized_scheme(scheme, language)
    if language == "ಕನ್ನಡ":
        return (
            f"🏛 ಯೋಜನೆ: {localized['name']}\n\n"
            f"💰 ಪ್ರಯೋಜನ: {localized['benefit']}\n\n"
            f"👨‍🌾 ಅರ್ಹತೆ: {localized['eligibility']}\n\n"
            f"🔗 ಅಧಿಕೃತ ವಿವರಗಳು / ಅರ್ಜಿ: {localized['url']}"
        )

    return (
        f"🏛 Scheme: {localized['name']}\n\n"
        f"💰 Benefit: {localized['benefit']}\n\n"
        f"👨‍🌾 Eligibility: {localized['eligibility']}\n\n"
        f"🔗 Official details / application: {localized['url']}"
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
