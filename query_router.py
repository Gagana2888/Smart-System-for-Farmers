import re


# ============================================================
# INTENT KEYWORDS
# ============================================================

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
    "insurance",
    "credit card",
    "yojana",
    "financial assistance",
]


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_query(query):

    if not query:
        return ""

    query = str(query).lower().strip()

    # Replace punctuation with spaces
    query = re.sub(r"[^a-zA-Z0-9\s-]", " ", query)

    # Remove extra spaces
    query = re.sub(r"\s+", " ", query)

    return query


# ============================================================
# KEYWORD MATCHING
# ============================================================

def contains_keyword(query, keyword):

    # Multi-word phrases
    if " " in keyword or "-" in keyword:
        return keyword in query

    # Single words only
    return bool(
        re.search(
            r"\b" + re.escape(keyword) + r"\b",
            query
        )
    )


def count_matches(query, keywords):

    count = 0

    for keyword in keywords:
        if contains_keyword(query, keyword):
            count += 1

    return count


# ============================================================
# INTENT DETECTION
# ============================================================

def detect_intent(query):

    query = normalize_query(query)

    if not query:
        return "general"


    # --------------------------------------------------------
    # Count matches
    # --------------------------------------------------------

    weather_score = count_matches(
        query,
        WEATHER_KEYWORDS
    )

    crop_score = count_matches(
        query,
        CROP_KEYWORDS
    )

    scheme_score = count_matches(
        query,
        SCHEME_KEYWORDS
    )


    # --------------------------------------------------------
    # Strong scheme phrases
    # --------------------------------------------------------

    strong_scheme_phrases = [
        "government scheme",
        "pm kisan",
        "pm-kisan",
        "subsidy",
        "yojana",
        "financial assistance",
    ]

    for phrase in strong_scheme_phrases:
        if phrase in query:
            return "scheme"


    # --------------------------------------------------------
    # Strong crop phrases
    # --------------------------------------------------------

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

    for phrase in strong_crop_phrases:
        if phrase in query:
            return "crop"


    # --------------------------------------------------------
    # Strong weather phrases
    # --------------------------------------------------------

    strong_weather_phrases = [
        "weather today",
        "weather forecast",
        "current weather",
        "temperature today",
        "will it rain",
        "is it going to rain",
        "rain today",
    ]

    for phrase in strong_weather_phrases:
        if phrase in query:
            return "weather"


    # --------------------------------------------------------
    # Compare scores
    # --------------------------------------------------------

    scores = {
        "weather": weather_score,
        "crop": crop_score,
        "scheme": scheme_score,
    }

    highest_score = max(scores.values())

    if highest_score == 0:
        return "general"


    # --------------------------------------------------------
    # Priority for equal scores
    #
    # Scheme > Crop > Weather
    #
    # This avoids cases such as:
    # "farming government scheme"
    # being detected as crop.
    # --------------------------------------------------------

    if scheme_score == highest_score:
        return "scheme"

    if crop_score == highest_score:
        return "crop"

    return "weather"


# ============================================================
# OPTIONAL TESTING
# ============================================================

if __name__ == "__main__":

    test_queries = [
        "What is the weather today?",
        "Will it rain tomorrow?",
        "Which crop should I grow?",
        "Which crop is suitable for my soil?",
        "Tell me about government schemes",
        "How can I get PM Kisan?",
        "I need a subsidy for farming",
        "I am training my team today",
    ]

    for query in test_queries:
        print(
            f"{query} -> {detect_intent(query)}"
        )