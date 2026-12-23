import re
from difflib import get_close_matches


# ============================================================
# CITY ALIASES
# ============================================================

CITY_ALIASES = {

    # ---------------- Karnataka ----------------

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


    # ---------------- Other Indian Cities ----------------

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


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text):
    """
    Cleans user input so that different spacing,
    punctuation and capitalization do not affect matching.
    """

    if not text:
        return ""

    text = str(text).lower().strip()

    # Replace punctuation with spaces
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)

    # Remove extra spaces
    text = re.sub(r"\s+", " ", text)

    return text


# ============================================================
# CITY EXTRACTION
# ============================================================

def extract_city(query):

    if not query:
        return None

    query = normalize_text(query)

    if not query:
        return None


    # --------------------------------------------------------
    # 1. Exact city/alias match
    # --------------------------------------------------------

    # Longest names first.
    # Example:
    # "bangalore rural" should be checked before "bangalore".
    aliases = sorted(
        CITY_ALIASES.keys(),
        key=len,
        reverse=True
    )

    for city_alias in aliases:

        # Match complete words only
        pattern = r"\b" + re.escape(city_alias) + r"\b"

        if re.search(pattern, query):
            return CITY_ALIASES[city_alias]


    # --------------------------------------------------------
    # 2. Fuzzy matching for small spelling mistakes
    # --------------------------------------------------------

    words = query.split()

    # Try one-word candidates
    for word in words:

        matches = get_close_matches(
            word,
            aliases,
            n=1,
            cutoff=0.80
        )

        if matches:
            matched_alias = matches[0]

            # Only accept fuzzy result when it is
            # actually a one-word city alias.
            if " " not in matched_alias:
                return CITY_ALIASES[matched_alias]


    # --------------------------------------------------------
    # 3. Try two-word combinations
    # --------------------------------------------------------

    for i in range(len(words) - 1):

        two_words = words[i] + " " + words[i + 1]

        matches = get_close_matches(
            two_words,
            aliases,
            n=1,
            cutoff=0.75
        )

        if matches:

            matched_alias = matches[0]

            return CITY_ALIASES[matched_alias]


    # --------------------------------------------------------
    # 4. Nothing recognized
    # --------------------------------------------------------

    return None