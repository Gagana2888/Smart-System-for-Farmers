"""City name normalization and extraction helpers."""

from difflib import get_close_matches
import re
from typing import Optional

CITY_ALIASES = {
    # Karnataka
    "bagalkot": "Bagalkot",
    "bagalkote": "Bagalkot",
    "ballari": "Ballari",
    "bellary": "Ballari",
    "belagavi": "Belagavi",
    "belgaum": "Belagavi",
    "bangalore": "Bangalore",
    "bengaluru": "Bangalore",
    "bangaluru": "Bangalore",
    "bangalore rural": "Bangalore Rural",
    "bengaluru rural": "Bangalore Rural",
    "bangalore urban": "Bangalore",
    "bengaluru urban": "Bangalore",
    "bidar": "Bidar",
    "chamarajanagar": "Chamarajanagar",
    "chamaraja nagar": "Chamarajanagar",
    "chikkaballapur": "Chikkaballapur",
    "chikballapur": "Chikkaballapur",
    "chikkaballapura": "Chikkaballapur",
    "chikkamagaluru": "Chikkamagaluru",
    "chikmagalur": "Chikkamagaluru",
    "chikkamagalur": "Chikkamagaluru",
    "chitradurga": "Chitradurga",
    "dakshina kannada": "Dakshina Kannada",
    "south canara": "Dakshina Kannada",
    "mangalore": "Mangalore",
    "mangaluru": "Mangalore",
    "davanagere": "Davanagere",
    "dharwad": "Dharwad",
    "gadag": "Gadag",
    "hassan": "Hassan",
    "haveri": "Haveri",
    "kalaburagi": "Kalaburagi",
    "gulbarga": "Kalaburagi",
    "kodagu": "Kodagu",
    "coorg": "Kodagu",
    "madikeri": "Madikeri",
    "kolar": "Kolar",
    "koppal": "Koppal",
    "mandya": "Mandya",
    "mysore": "Mysore",
    "mysuru": "Mysore",
    "raichur": "Raichur",
    "ramanagara": "Ramanagara",
    "ramanagaram": "Ramanagara",
    "ramnagara": "Ramanagara",
    "shivamogga": "Shivamogga",
    "shimoga": "Shivamogga",
    "tumakuru": "Tumakuru",
    "tumkur": "Tumakuru",
    "udupi": "Udupi",
    "uttara kannada": "Uttara Kannada",
    "north canara": "Uttara Kannada",
    "karwar": "Karwar",
    "vijayanagara": "Vijayanagara",
    "vijayanagar": "Vijayanagara",
    "hospet": "Hospet",
    "hosapete": "Hospet",
    "vijayapura": "Vijayapura",
    "bijapur": "Vijayapura",
    "yadgiri": "Yadgiri",
    "yadgir": "Yadgiri",
    # Other Indian Cities
    "hyderabad": "Hyderabad",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "chennai": "Chennai",
    "madras": "Chennai",
    "kolkata": "Kolkata",
    "calcutta": "Kolkata",
    "pune": "Pune",
    "ahmedabad": "Ahmedabad",
    "jaipur": "Jaipur",
    "lucknow": "Lucknow",
    "bhopal": "Bhopal",
    "patna": "Patna",
    "kochi": "Kochi",
    "coimbatore": "Coimbatore",
}


def normalize_text(text: str) -> str:
    """Clean user input so spacing, punctuation, and casing don't affect matching."""
    if not text:
        return ""
    text = str(text).lower().strip()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text)


def extract_city(query: str) -> Optional[str]:
    """Extract a canonical Indian city name from a natural-language query."""
    if not query:
        return None

    cleaned = normalize_text(query)
    if not cleaned:
        return None

    # Check longest aliases first (e.g., "bangalore rural" before "bangalore")
    aliases = sorted(CITY_ALIASES.keys(), key=len, reverse=True)
    for city_alias in aliases:
        pattern = r"\b" + re.escape(city_alias) + r"\b"
        if re.search(pattern, cleaned):
            return CITY_ALIASES[city_alias]

    # Single-word fuzzy match for small typos
    words = cleaned.split()
    for word in words:
        matches = get_close_matches(word, aliases, n=1, cutoff=0.80)
        if matches and " " not in matches[0]:
            return CITY_ALIASES[matches[0]]

    # Two-word fuzzy match
    for i in range(len(words) - 1):
        two_words = f"{words[i]} {words[i + 1]}"
        matches = get_close_matches(two_words, aliases, n=1, cutoff=0.75)
        if matches:
            return CITY_ALIASES[matches[0]]

    return None
