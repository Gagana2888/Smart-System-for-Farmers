"""Intent detection for farmer natural-language queries."""

import re
from typing import List

WEATHER_KEYWORDS = [
    "weather",
    "rain",
    "temperature",
    "climate",
    "humidity",
    "wind",
    "forecast",
    "rainfall",
    "hot",
    "cold",
]

CROP_KEYWORDS = [
    "crop",
    "soil",
    "fertilizer",
    "seed",
    "cultivation",
    "harvest",
    "sowing",
    "grow",
    "plant",
    "farming",
]

SCHEME_KEYWORDS = [
    "scheme",
    "government scheme",
    "government",
    "subsidy",
    "loan",
    "pm kisan",
    "pm-kisan",
    "pmkisan",
    "pmfby",
    "kcc",
    "pm kusum",
    "pm-kusum",
    "pm kmy",
    "pm-kmy",
    "pkvy",
    "pdmc",
    "nmnf",
    "aif",
    "soil health card",
    "soil health",
    "crop insurance",
    "insurance",
    "credit card",
    "yojana",
    "financial assistance",
]


def normalize_query(query: str) -> str:
    """Normalize text for keyword and phrase matching."""
    if not query:
        return ""
    text = str(query).lower().strip()
    text = re.sub(r"[^a-zA-Z0-9\s-]", " ", text)
    return re.sub(r"\s+", " ", text)


def contains_keyword(query: str, keyword: str) -> bool:
    """Match multi-word phrases as substrings and single words on word boundaries."""
    if " " in keyword or "-" in keyword:
        return keyword in query
    return bool(re.search(r"\b" + re.escape(keyword) + r"\b", query))


def count_matches(query: str, keywords: List[str]) -> int:
    """Count how many keywords from a list match the normalized query."""
    return sum(1 for kw in keywords if contains_keyword(query, kw))


def detect_intent(query: str) -> str:
    """Classify a farmer query into 'weather', 'crop', 'scheme', or 'general'."""
    cleaned = normalize_query(query)
    if not cleaned:
        return "general"

    weather_score = count_matches(cleaned, WEATHER_KEYWORDS)
    crop_score = count_matches(cleaned, CROP_KEYWORDS)
    scheme_score = count_matches(cleaned, SCHEME_KEYWORDS)

    strong_scheme_phrases = [
        "government scheme",
        "pm kisan",
        "pm-kisan",
        "pmkisan",
        "pmfby",
        "fasal bima",
        "crop insurance",
        "soil health card",
        "soil health",
        "kisan credit card",
        "pm kusum",
        "pm-kusum",
        "pm kmy",
        "pm-kmy",
        "subsidy",
        "yojana",
        "financial assistance",
    ]
    if any(contains_keyword(cleaned, phrase) for phrase in strong_scheme_phrases):
        return "scheme"

    strong_crop_phrases = [
        "which crop",
        "which crops",
        "what crop",
        "what crops",
        "crop recommendation",
        "crop recommend",
        "suitable crop",
        "best crop",
        "crop to grow",
        "what should i grow",
    ]
    if any(phrase in cleaned for phrase in strong_crop_phrases):
        return "crop"

    strong_weather_phrases = [
        "weather today",
        "weather forecast",
        "current weather",
        "temperature today",
        "will it rain",
        "is it going to rain",
        "rain today",
    ]
    if any(phrase in cleaned for phrase in strong_weather_phrases):
        return "weather"

    scores = {
        "weather": weather_score,
        "crop": crop_score,
        "scheme": scheme_score,
    }
    highest_score = max(scores.values())
    if highest_score == 0:
        return "general"

    # Priority for ties: Scheme > Crop > Weather
    if scheme_score == highest_score:
        return "scheme"
    if crop_score == highest_score:
        return "crop"
    return "weather"
