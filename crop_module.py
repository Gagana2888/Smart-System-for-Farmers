"""Smart Crop Advisory module: Top 3 ML recommendations, soil guidance, weather suitability, and NPK advisory."""

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from deep_translator import GoogleTranslator
import joblib
import pandas as pd

from weather_module import get_weather

PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_ROOT / "crop_model.pkl"
PROFILES_PATH = PROJECT_ROOT / "crop_feature_profiles.json"
COMPARISON_PATH = PROJECT_ROOT / "crop_model_comparison.json"

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

# Load trained ML model and reference artifacts
model = joblib.load(MODEL_PATH)
CROP_PROFILES: Dict[str, Dict[str, Dict[str, float]]] = (
    json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    if PROFILES_PATH.exists()
    else {}
)
MODEL_METADATA: Dict[str, Any] = (
    json.loads(COMPARISON_PATH.read_text(encoding="utf-8"))
    if COMPARISON_PATH.exists()
    else {}
)

# Soil compatibility strictly using ONLY the 22 crop classes present in Crop_recommendation.csv.
# Note: The ML dataset does not include soil_type; this dictionary is a separate general advisory layer.
SOIL_CROPS: Dict[str, List[str]] = {
    "Black Soil": ["cotton", "pigeonpeas", "chickpea", "maize", "blackgram", "mungbean"],
    "Red Soil": ["pigeonpeas", "maize", "cotton", "chickpea", "mango", "mothbeans", "pomegranate"],
    "Red Loamy Soil": ["maize", "pigeonpeas", "cotton", "chickpea", "banana", "papaya", "mango"],
    "Laterite Soil": ["coffee", "coconut", "banana", "mango", "papaya"],
    "Alluvial Soil": ["rice", "maize", "jute", "banana", "lentil", "mungbean", "blackgram"],
    "Sandy Soil": ["watermelon", "muskmelon", "coconut", "mothbeans", "pomegranate"],
    "Clayey Soil": ["rice", "jute", "maize", "blackgram", "lentil"],
}

SOIL_GUIDANCE = {
    "Black Soil": {
        "en": "High moisture-retaining clay-rich soil; generally suits deep-rooted and rainfed crops such as cotton and pulses.",
        "kn": "ತೇವಾಂಶವನ್ನು ಚೆನ್ನಾಗಿ ಹಿಡಿದಿಡುವ ಕಪ್ಪು ಮಣ್ಣು; ಹತ್ತಿ ಮತ್ತು ಬೇಳೆಕಾಳುಗಳಂತಹ ಬೆಳೆಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
    "Red Soil": {
        "en": "Well-drained light-to-medium textured soil; generally suits pulses, maize, cotton, and drought-tolerant fruit crops.",
        "kn": "ಚೆನ್ನಾಗಿ ನೀರು ಬಸಿದುಹೋಗುವ ಕೆಂಪು ಮಣ್ಣು; ಬೇಳೆಕಾಳು, ಮೆಕ್ಕೆಜೋಳ, ಹತ್ತಿ ಮತ್ತು ಹಣ್ಣಿನ ಬೆಳೆಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
    "Red Loamy Soil": {
        "en": "Balanced drainage and aeration; generally supports cereals, pulses, and horticultural crops.",
        "kn": "ಸಮತೋಲಿತ ನೀರು ಬಸಿಯುವಿಕೆ ಮತ್ತು ಗಾಳಿಯಾಡುವಿಕೆ ಹೊಂದಿರುವ ಮಣ್ಣು; ಧಾನ್ಯ, ಬೇಳೆಕಾಳು ಮತ್ತು ತೋಟಗಾರಿಕಾ ಬೆಳೆಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
    "Laterite Soil": {
        "en": "Porous, slightly acidic soil common in high-rainfall regions; generally suits plantation and tropical fruit crops.",
        "kn": "ಹೆಚ್ಚು ಮಳೆ ಬೀಳುವ ಪ್ರದೇಶಗಳಲ್ಲಿ ಕಂಡುಬರುವ ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು; ಕಾಫಿ, ತೆಂಗು ಮತ್ತು ಉಷ್ಣವಲಯದ ಹಣ್ಣುಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
    "Alluvial Soil": {
        "en": "Fertile, moisture-supportive river-basin soil; generally suits rice, maize, jute, banana, and pulses.",
        "kn": "ಫಲವತ್ತಾದ ಮೆಕ್ಕಲು ಮಣ್ಣು; ಭತ್ತ, ಮೆಕ್ಕೆಜೋಳ, ಸೆಣಬು, ಬಾಳೆ ಮತ್ತು ಬೇಳೆಕಾಳುಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
    "Sandy Soil": {
        "en": "Fast-draining light soil with lower water retention; generally suits melons, coconut, and hardy dryland crops.",
        "kn": "ಬೇಗ ನೀರು ಬಸಿದುಹೋಗುವ ಮರಳು ಮಣ್ಣು; ಕಲ್ಲಂಗಡಿ, ಕರಬೂಜ, ತೆಂಗು ಮತ್ತು ಒಣಭೂಮಿ ಬೆಳೆಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
    "Clayey Soil": {
        "en": "Heavy soil with strong water retention; generally suits water-loving crops like rice and jute when drainage is managed.",
        "kn": "ಹೆಚ್ಚು ನೀರು ಹಿಡಿದಿಡುವ ಜೇಡಿ ಮಣ್ಣು; ಭತ್ತ ಮತ್ತು ಸೆಣಬುಗಳಂತಹ ಬೆಳೆಗಳಿಗೆ ನೀರು ನಿರ್ವಹಣೆಯೊಂದಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತ.",
    },
}

SOIL_NAMES_KN = {
    "Black Soil": "ಕಪ್ಪು ಮಣ್ಣು",
    "Red Soil": "ಕೆಂಪು ಮಣ್ಣು",
    "Red Loamy Soil": "ಕೆಂಪು ಜೇಡಿ ಮಣ್ಣು",
    "Laterite Soil": "ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು",
    "Alluvial Soil": "ಮೆಕ್ಕಲು ಮಣ್ಣು",
    "Sandy Soil": "ಮರಳು ಮಣ್ಣು",
    "Clayey Soil": "ಜೇಡಿ ಮಣ್ಣು",
}

CROP_NAMES_KN = {
    "apple": "ಸೇಬು",
    "banana": "ಬಾಳೆಹಣ್ಣು",
    "blackgram": "ಉದ್ದು",
    "chickpea": "ಕಡಲೆ",
    "coconut": "ತೆಂಗು",
    "coffee": "ಕಾಫಿ",
    "cotton": "ಹತ್ತಿ",
    "grapes": "ದ್ರಾಕ್ಷಿ",
    "jute": "ಸೆಣಬು",
    "kidneybeans": "ರಾಜ್ಮಾ",
    "lentil": "ಮಸೂರ್ ಬೇಳೆ",
    "maize": "ಮೆಕ್ಕೆಜೋಳ",
    "mango": "ಮಾವು",
    "mothbeans": "ಮಟ್ಕಿ ಬೇಳೆ",
    "mungbean": "ಹೆಸರುಕಾಳು",
    "muskmelon": "ಕರಬೂಜ",
    "orange": "ಕಿತ್ತಳೆ",
    "papaya": "ಪಪ್ಪಾಯಿ",
    "pigeonpeas": "ತೊಗರಿ ಬೇಳೆ",
    "pomegranate": "ದಾಳಿಂಬೆ",
    "rice": "ಭತ್ತ (ಅಕ್ಕಿ)",
    "watermelon": "ಕಲ್ಲಂಗಡಿ",
}

FEATURE_LABELS_EN = {
    "N": "Nitrogen (N)",
    "P": "Phosphorus (P)",
    "K": "Potassium (K)",
    "temperature": "Temperature",
    "humidity": "Humidity",
    "ph": "Soil pH",
    "rainfall": "Rainfall",
}

FEATURE_LABELS_KN = {
    "N": "ಸಾರಜನಕ (N)",
    "P": "ರಂಜಕ (P)",
    "K": "ಪೊಟ್ಯಾಸಿಯಮ್ (K)",
    "temperature": "ತಾಪಮಾನ",
    "humidity": "ತೇವಾಂಶ",
    "ph": "ಮಣ್ಣಿನ pH",
    "rainfall": "ಮಳೆ",
}

# Dataset-level quartile bounds (25th and 75th percentile from Crop_recommendation.csv)
# Used strictly as a general reference against model input distribution, NOT lab soil calibration.
DATASET_NPK_QUARTILES = {
    "N": {"q25": 21.0, "q75": 84.25, "min": 0.0, "max": 140.0},
    "P": {"q25": 28.0, "q75": 68.0, "min": 5.0, "max": 145.0},
    "K": {"q25": 20.0, "q75": 49.0, "min": 5.0, "max": 205.0},
}


def _crop_display_name(crop_key: str, language: str) -> str:
    if language == "ಕನ್ನಡ":
        return CROP_NAMES_KN.get(crop_key.lower(), crop_key.title())
    return crop_key.title()


def _format_model_score(score: float, language: str) -> str:
    pct = score * 100.0
    if pct < 0.01:
        return "<0.01%" if language == "English" else "<0.01%"
    return f"{pct:.2f}%"


def _build_crop_explanation(
    crop_key: str,
    inputs: Dict[str, float],
    language: str,
) -> Dict[str, str]:
    """Compare user inputs against the crop's dataset profile for a transparent explanation."""
    profile = CROP_PROFILES.get(crop_key.lower(), {})
    if not profile:
        return {
            "explanation": (
                "Recommended based on similarity to your soil nutrients and local weather conditions."
                if language == "English"
                else "ನಿಮ್ಮ ಮಣ್ಣಿನ ಪೋಷಕಾಂಶಗಳು ಮತ್ತು ಸ್ಥಳೀಯ ಹವಾಮಾನ ಪರಿಸ್ಥಿತಿಗಳ ಆಧಾರದ ಮೇಲೆ ಶಿಫಾರಸು ಮಾಡಲಾಗಿದೆ."
            ),
            "weather_suitability": (
                "General climate match evaluated by the trained model."
                if language == "English"
                else "ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯಿಂದ ಹವಾಮಾನ ಹೊಂದಾಣಿಕೆ ಪರಿಶೀಲಿಸಲಾಗಿದೆ."
            ),
        }

    matched_features = []
    lower_features = []
    higher_features = []
    labels = FEATURE_LABELS_KN if language == "ಕನ್ನಡ" else FEATURE_LABELS_EN

    for col in FEATURE_COLUMNS:
        stats = profile.get(col)
        if not stats:
            continue
        val = float(inputs[col])
        if stats["min"] <= val <= stats["max"]:
            matched_features.append(labels[col])
        elif val < stats["min"]:
            lower_features.append(labels[col])
        else:
            higher_features.append(labels[col])

    # Weather-specific comparison
    weather_matches = []
    weather_notes = []
    for w_col in ["temperature", "humidity", "rainfall"]:
        stats = profile.get(w_col)
        if not stats:
            continue
        val = float(inputs[w_col])
        if stats["min"] <= val <= stats["max"]:
            weather_matches.append(labels[w_col])
        elif val < stats["min"]:
            if language == "ಕನ್ನಡ":
                weather_notes.append(f"{labels[w_col]} ({val}) ಸಾಮಾನ್ಯ ಶ್ರೇಣಿಗಿಂತ ({stats['min']}–{stats['max']}) ಕಡಿಮೆಯಾಗಿದೆ")
            else:
                weather_notes.append(f"{labels[w_col]} ({val}) is below its typical range ({stats['min']}–{stats['max']})")
        else:
            if language == "ಕನ್ನಡ":
                weather_notes.append(f"{labels[w_col]} ({val}) ಸಾಮಾನ್ಯ ಶ್ರೇಣಿಗಿಂತ ({stats['min']}–{stats['max']}) ಹೆಚ್ಚಾಗಿದೆ")
            else:
                weather_notes.append(f"{labels[w_col]} ({val}) is above its typical range ({stats['min']}–{stats['max']})")

    if language == "ಕನ್ನಡ":
        if not lower_features and not higher_features:
            explanation = "ನಿಮ್ಮ ಪೋಷಕಾಂಶಗಳು ಮತ್ತು ಹವಾಮಾನ ಈ ಬೆಳೆಯ ಸಾಮಾನ್ಯ ಶ್ರೇಣಿಗೆ ಚೆನ್ನಾಗಿ ಹೊಂದುತ್ತವೆ."
        else:
            mismatch_parts = []
            if lower_features:
                mismatch_parts.append(f"ಕಡಿಮೆ: {', '.join(lower_features)}")
            if higher_features:
                mismatch_parts.append(f"ಹೆಚ್ಚು: {', '.join(higher_features)}")
            explanation = f"ಪೋಷಕಾಂಶ/ಹವಾಮಾನಕ್ಕೆ ಹೊಂದುತ್ತದೆ ({'; '.join(mismatch_parts)})."

        if len(weather_matches) == 3:
            weather_suit = "ತಾಪಮಾನ, ತೇವಾಂಶ ಮತ್ತು ಮಳೆ ಸೂಕ್ತವಾಗಿವೆ."
        else:
            weather_suit = "; ".join(weather_notes) + "." if weather_notes else "ಹವಾಮಾನ ಪರಿಶೀಲಿಸಲಾಗಿದೆ."
    else:
        if not lower_features and not higher_features:
            explanation = "Matches your nutrient levels and local weather well."
        else:
            mismatch_parts = []
            if lower_features:
                mismatch_parts.append(f"lower {', '.join(lower_features)}")
            if higher_features:
                mismatch_parts.append(f"higher {', '.join(higher_features)}")
            explanation = f"Good match overall, though {' and '.join(mismatch_parts)} than typical range."

        if len(weather_matches) == 3:
            weather_suit = "Temperature, humidity, and rainfall fit this crop's range."
        else:
            weather_suit = "; ".join(weather_notes) + "." if weather_notes else "Climate checked."

    return {"explanation": explanation, "weather_suitability": weather_suit}


def _evaluate_soil_suitability(crop_key: str, soil_type: str, language: str) -> Dict[str, Any]:
    """Separate general soil suitability check (never overrides ML ranking)."""
    suitable_list = SOIL_CROPS.get(soil_type, [])
    is_match = crop_key.lower() in suitable_list
    soil_display = SOIL_NAMES_KN.get(soil_type, soil_type) if language == "ಕನ್ನಡ" else soil_type

    if language == "ಕನ್ನಡ":
        if is_match:
            note = f"ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ: {soil_display} ಈ ಬೆಳೆಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತವಾಗಿದೆ (ಇದು ML ಮಾದರಿಯ ಬದಲು ಪ್ರತ್ಯೇಕ ಸಾಮಾನ್ಯ ಸಲಹೆಯಾಗಿದೆ)."
        else:
            note = f"ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ: {soil_display} ನಲ್ಲಿ ಬೆಳೆಯುವ ಮೊದಲು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ (ಈ ಮಣ್ಣು ವರ್ಗವು ಪ್ರತ್ಯೇಕ ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನವಾಗಿದೆ)."
    else:
        if is_match:
            note = f"General guidance: {soil_display} commonly supports this crop (separate advisory layer, not learned by the ML model)."
        else:
            note = f"General guidance: Not listed as a primary match for {soil_display}; verify local variety suitability (general guidance only)."

    return {"suitable": is_match, "note": note}


def build_fertilizer_advisory(N: float, P: float, K: float, ph: float, language: str) -> Dict[str, Any]:
    """Provide educational NPK & pH guidance without inventing uncalibrated fertilizer doses."""
    roles = (
        {
            "N": "ಸಾರಜನಕ (N): ಎಲೆಗಳ ಬೆಳವಣಿಗೆ ಮತ್ತು ಹಸಿರು ಪತ್ರಹರಿತ್ತು (chlorophyll) ಅಭಿವೃದ್ಧಿಗೆ ನೆರವಾಗುತ್ತದೆ.",
            "P": "ರಂಜಕ (P): ಬೇರುಗಳ ಬಲವಾದ ಬೆಳವಣಿಗೆ, ಹೂ ಬಿಡುವಿಕೆ ಮತ್ತು ಬೀಜ ರೂಪುಗೊಳ್ಳುವಿಕೆಗೆ ಅಗತ್ಯ.",
            "K": "ಪೊಟ್ಯಾಸಿಯಮ್ (K): ನೀರಿನ ಸಮತೋಲನ, ರೋಗ ನಿರೋಧಕ ಶಕ್ತಿ ಮತ್ತು ಬೆಳೆಯ ಗುಣಮಟ್ಟವನ್ನು ಹೆಚ್ಚಿಸುತ್ತದೆ.",
        }
        if language == "ಕನ್ನಡ"
        else {
            "N": "Nitrogen (N): Supports vegetative leaf growth and healthy green foliage.",
            "P": "Phosphorus (P): Essential for root development, flowering, and seed/fruit formation.",
            "K": "Potassium (K): Strengthens water regulation, plant vigor, and disease/stress resilience.",
        }
    )

    observations = []
    short_levels = {}
    for key, val in [("N", N), ("P", P), ("K", K)]:
        q = DATASET_NPK_QUARTILES[key]
        label = FEATURE_LABELS_KN[key] if language == "ಕನ್ನಡ" else FEATURE_LABELS_EN[key]
        if val < q["q25"]:
            short_levels[key] = "ಕಡಿಮೆ" if language == "ಕನ್ನಡ" else "Low"
            if language == "ಕನ್ನಡ":
                observations.append(f"{label} ({val}) ಮಾದರಿಯ ಇನ್‌ಪುಟ್ ಶ್ರೇಣಿಯಲ್ಲಿ ಕೆಳಮಟ್ಟದಲ್ಲಿದೆ (Q25: {q['q25']}).")
            else:
                observations.append(f"{label} ({val}) is in the lower quartile of the model input range (below {q['q25']}).")
        elif val > q["q75"]:
            short_levels[key] = "ಹೆಚ್ಚು" if language == "ಕನ್ನಡ" else "High"
            if language == "ಕನ್ನಡ":
                observations.append(f"{label} ({val}) ಮಾದರಿಯ ಇನ್‌ಪುಟ್ ಶ್ರೇಣಿಯಲ್ಲಿ ಮೇಲ್ಮಟ್ಟದಲ್ಲಿದೆ (Q75: {q['q75']}).")
            else:
                observations.append(f"{label} ({val}) is in the upper quartile of the model input range (above {q['q75']}).")
        else:
            short_levels[key] = "ಮಧ್ಯಮ" if language == "ಕನ್ನಡ" else "Medium"
            if language == "ಕನ್ನಡ":
                observations.append(f"{label} ({val}) ಮಾದರಿಯ ಮಧ್ಯಮ ಇನ್‌ಪುಟ್ ಶ್ರೇಣಿಯಲ್ಲಿದೆ ({q['q25']}–{q['q75']}).")
            else:
                observations.append(f"{label} ({val}) is within the mid-range of model inputs ({q['q25']}–{q['q75']}).")

    if ph < 5.5:
        ph_status = "ಆಮ್ಲೀಯ" if language == "ಕನ್ನಡ" else "Acidic"
        ph_note = (
            f"ಮಣ್ಣಿನ pH ({ph}) ಆಮ್ಲೀಯವಾಗಿದೆ; ಪೋಷಕಾಂಶಗಳ ಲಭ್ಯತೆಯ ಮೇಲೆ ಪರಿಣಾಮ ಬೀರಬಹುದು."
            if language == "ಕನ್ನಡ"
            else f"Soil pH ({ph}) is acidic, which can affect nutrient availability."
        )
    elif ph > 7.5:
        ph_status = "ಕ್ಷಾರೀಯ" if language == "ಕನ್ನಡ" else "Alkaline"
        ph_note = (
            f"ಮಣ್ಣಿನ pH ({ph}) ಕ್ಷಾರೀಯವಾಗಿದೆ; ಸೂಕ್ಷ್ಮ ಪೋಷಕಾಂಶಗಳ ಹೀರಿಕೊಳ್ಳುವಿಕೆ ಕಡಿಮೆಯಾಗಬಹುದು."
            if language == "ಕನ್ನಡ"
            else f"Soil pH ({ph}) is alkaline, which can reduce micronutrient uptake."
        )
    else:
        ph_status = "ತಟಸ್ಥ (ಸೂಕ್ತ)" if language == "ಕನ್ನಡ" else "Near-neutral"
        ph_note = (
            f"ಮಣ್ಣಿನ pH ({ph}) ಸಾಮಾನ್ಯ ತಟಸ್ಥ ಶ್ರೇಣಿಯಲ್ಲಿದೆ (5.5–7.5)."
            if language == "ಕನ್ನಡ"
            else f"Soil pH ({ph}) is in the generally favorable near-neutral range (5.5–7.5)."
        )

    short_status = (
        f"N: {short_levels['N']} ({N}) | P: {short_levels['P']} ({P}) | K: {short_levels['K']} ({K}) | pH: {ph_status} ({ph})"
    )
    short_roles = (
        "N: ಎಲೆ ಬೆಳವಣಿಗೆ | P: ಬೇರು ಮತ್ತು ಹೂವು | K: ರೋಗ ನಿರೋಧಕತೆ"
        if language == "ಕನ್ನಡ"
        else "N: Leaf growth | P: Roots & flowering | K: Plant strength"
    )
    short_disclaimer = (
        "ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ ಮಾತ್ರ — ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣಕ್ಕಾಗಿ ಅಧಿಕೃತ ಮಣ್ಣು ಪರೀಕ್ಷೆ (Soil Health Card) ಮಾಡಿಸಿ."
        if language == "ಕನ್ನಡ"
        else "General guidance only (not a lab soil-test prescription). Get a certified soil test before applying fertilizers."
    )

    disclaimer = (
        "ಗಮನಿಸಿ: ಇದು ಸಾಮಾನ್ಯ ಶೈಕ್ಷಣಿಕ ಮಾರ್ಗದರ್ಶನ ಮಾತ್ರ. ಈ ವ್ಯವಸ್ಥೆಯು ಪ್ರಮಾಣೀಕೃತ ಪ್ರಯೋಗಾಲಯದ NPK ಘಟಕಗಳನ್ನು ಅಥವಾ ನಿಖರ ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣವನ್ನು ಅಳೆಯುವುದಿಲ್ಲ. ಯಾವುದೇ ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣ ಅಥವಾ ವೇಳಾಪಟ್ಟಿಗಾಗಿ ದಯವಿಟ್ಟು ಅಧಿಕೃತ ಮಣ್ಣು ಪರೀಕ್ಷೆ (Soil Health Card) ಮಾಡಿಸಿ ಮತ್ತು ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಗಳನ್ನು ಸಂಪರ್ಕಿಸಿ."
        if language == "ಕನ್ನಡ"
        else "Important: This is general educational guidance compared only against the dataset's input distribution—not a calibrated lab soil-test prescription. No fertilizer dosage or schedule is generated here. Please get a certified soil test (e.g., Soil Health Card) and consult your local agricultural extension officer before applying fertilizers."
    )

    return {
        "roles": roles,
        "observations": observations,
        "ph_note": ph_note,
        "disclaimer": disclaimer,
        "short_status": short_status,
        "short_roles": short_roles,
        "short_disclaimer": short_disclaimer,
    }


WEATHER_ADVICE_KN = {
    "Rain is present. Avoid pesticide spraying and protect harvested crops.": "ಮಳೆ ಇದೆ. ಕೀಟನಾಶಕ ಸಿಂಪಡಿಸುವುದನ್ನು ತಪ್ಪಿಸಿ ಮತ್ತು ಕೊಯ್ಲು ಮಾಡಿದ ಬೆಳೆಗಳನ್ನು ರಕ್ಷಿಸಿ.",
    "High temperature detected. Ensure proper irrigation for crops.": "ಹೆಚ್ಚಿನ ತಾಪಮಾನವಿದೆ. ಬೆಳೆಗಳಿಗೆ ಸಮರ್ಪಕ ನೀರಾವರಿ ವ್ಯವಸ್ಥೆ ಮಾಡಿ.",
    "Humidity is high. Monitor crops for fungal diseases.": "ತೇವಾಂಶ ಹೆಚ್ಚಾಗಿದೆ. ಶಿಲೀಂಧ್ರ ರೋಗಗಳಿಗಾಗಿ ಬೆಳೆಗಳನ್ನು ಗಮನಿಸಿ.",
    "Weather conditions are generally suitable for farming activities.": "ಹವಾಮಾನವು ಕೃಷಿ ಚಟುವಟಿಕೆಗಳಿಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಅನುಕೂಲಕರವಾಗಿದೆ.",
}


def _translate_weather_error_kn(error_text: str) -> str:
    try:
        translated = GoogleTranslator(source="en", target="kn").translate(error_text)
        return translated or "❌ ಹವಾಮಾನ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."
    except Exception:
        return "❌ ಹವಾಮಾನ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."


def recommend_crop_advisory(
    city: str,
    soil_type: str,
    N: float,
    P: float,
    K: float,
    ph: float,
    language: str = "English",
    weather_fetcher: Optional[Callable[[str], Union[Dict[str, Any], str]]] = None,
) -> Dict[str, Any]:
    """Return a structured Smart Crop Advisory including Top 3 ML recommendations, soil, weather, and fertilizer guidance."""
    if not city or not str(city).strip():
        err = (
            "❌ ಹವಾಮಾನ ಮಾಹಿತಿಗಾಗಿ ನಗರದ ಹೆಸರನ್ನು ನಮೂದಿಸಿ."
            if language == "ಕನ್ನಡ"
            else "❌ Please provide a city name to look up weather information."
        )
        return {"success": False, "error": err}

    fetcher = weather_fetcher or get_weather
    weather_data = fetcher(str(city).strip())
    if not isinstance(weather_data, dict):
        raw_err = str(weather_data) if weather_data else "❌ Unable to retrieve weather information."
        err = _translate_weather_error_kn(raw_err) if language == "ಕನ್ನಡ" else raw_err
        return {"success": False, "error": err}

    temperature = float(weather_data["temperature"])
    humidity = float(weather_data["humidity"])
    rainfall = float(weather_data["rainfall"])
    actual_city = str(weather_data.get("city", city))
    condition = str(weather_data.get("condition", ""))
    weather_advice_en = str(weather_data.get("advice", ""))

    if language == "ಕನ್ನಡ" and weather_advice_en:
        if weather_advice_en in WEATHER_ADVICE_KN:
            weather_advice_display = WEATHER_ADVICE_KN[weather_advice_en]
        else:
            try:
                weather_advice_display = GoogleTranslator(source="en", target="kn").translate(weather_advice_en)
            except Exception:
                weather_advice_display = weather_advice_en
    else:
        weather_advice_display = weather_advice_en

    input_dict = {
        "N": float(N),
        "P": float(P),
        "K": float(K),
        "temperature": temperature,
        "humidity": humidity,
        "ph": float(ph),
        "rainfall": rainfall,
    }
    input_df = pd.DataFrame(
        [[N, P, K, temperature, humidity, ph, rainfall]],
        columns=FEATURE_COLUMNS,
    )

    probabilities = model.predict_proba(input_df)[0]
    crop_names = model.classes_
    ranked_crops = sorted(
        zip(crop_names, probabilities),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    top_3 = []
    for idx, (crop_key, prob) in enumerate(ranked_crops[:3], start=1):
        crop_str = str(crop_key)
        exp = _build_crop_explanation(crop_str, input_dict, language)
        soil_eval = _evaluate_soil_suitability(crop_str, soil_type, language)
        top_3.append(
            {
                "rank": idx,
                "crop": crop_str,
                "crop_display": _crop_display_name(crop_str, language),
                "model_score": float(prob),
                "model_score_display": _format_model_score(float(prob), language),
                "explanation": exp["explanation"],
                "soil_suitable": soil_eval["suitable"],
                "soil_suitability": soil_eval["note"],
                "weather_suitability": exp["weather_suitability"],
            }
        )

    soil_display = SOIL_NAMES_KN.get(soil_type, soil_type) if language == "ಕನ್ನಡ" else soil_type
    soil_guidance_text = SOIL_GUIDANCE.get(soil_type, {}).get(
        "kn" if language == "ಕನ್ನಡ" else "en",
        "",
    )
    soil_crops_list = [
        _crop_display_name(c, language) for c in SOIL_CROPS.get(soil_type, [])
    ]

    fertilizer = build_fertilizer_advisory(N, P, K, ph, language)
    selected_model_name = MODEL_METADATA.get("selected_model", type(model).__name__)

    top1 = top_3[0]
    top2 = top_3[1]
    top3 = top_3[2]

    if language == "ಕನ್ನಡ":
        model_note = (
            f"ಮಾದರಿ ({selected_model_name}) ಸ್ಕೋರ್‌ಗಳು ಸಾಪೇಕ್ಷ ಆದ್ಯತೆಯನ್ನು ತೋರಿಸುತ್ತವೆ, ಕೃಷಿ ಯಶಸ್ಸಿನ ಖಾತರಿಯಲ್ಲ. ಮಣ್ಣಿನ ಸಲಹೆಯನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ತೋರಿಸಲಾಗಿದೆ."
        )
        soil_disclaimer = "ಸಾಮಾನ್ಯ ಕೃಷಿ ಮಾರ್ಗದರ್ಶನ ಮಾತ್ರ (ML ಶ್ರೇಣಿಯನ್ನು ಬದಲಾಯಿಸುವುದಿಲ್ಲ)."
        soil_speech = (
            f"{soil_display} {top1['crop_display']} ಬೆಳೆಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತವಾಗಿದೆ."
            if top1["soil_suitable"]
            else f"{soil_display}ನಲ್ಲಿ {top1['crop_display']} ಬೆಳೆಯುವ ಮೊದಲು ಸ್ಥಳೀಯ ಸಲಹೆ ಪಡೆಯಿರಿ."
        )
        speech_text = (
            f"{actual_city} ನಗರಕ್ಕೆ ಮೊದಲ ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ {top1['crop_display']}. "
            f"ಮುಂದಿನ ಆಯ್ಕೆಗಳು {top2['crop_display']} ಮತ್ತು {top3['crop_display']}. "
            f"{soil_speech} "
            f"{weather_advice_display}"
        ).strip()
        summary_text = (
            f"🌾 ಮೊದಲ 3 ಬೆಳೆ ಶಿಫಾರಸುಗಳು ({actual_city}):\n"
            + "\n".join(
                f"{item['rank']}. {item['crop_display']} — ಮಾದರಿ ಸ್ಕೋರ್: {item['model_score_display']}"
                for item in top_3
            )
            + f"\n\n🌱 ಮಣ್ಣಿನ ವಿಧ: {soil_display}\n{soil_guidance_text}"
        )
    else:
        model_note = (
            f"Model ({selected_model_name}) scores show relative suitability, not guaranteed cultivation success. Soil guidance is separate."
        )
        soil_disclaimer = "General guidance only (does not override ML ranking)."
        soil_speech = (
            f"{soil_display} generally suits {top1['crop_display']}."
            if top1["soil_suitable"]
            else f"Verify local suitability for {top1['crop_display']} in {soil_display}."
        )
        speech_text = (
            f"For {actual_city}, the top recommended crop is {top1['crop_display']}. "
            f"The next two options are {top2['crop_display']} and {top3['crop_display']}. "
            f"{soil_speech} "
            f"{weather_advice_display}"
        ).strip()
        summary_text = (
            f"🌾 Top 3 Crop Recommendations ({actual_city}):\n"
            + "\n".join(
                f"{item['rank']}. {item['crop_display']} — Model score: {item['model_score_display']}"
                for item in top_3
            )
            + f"\n\n🌱 Soil Type: {soil_display}\n{soil_guidance_text}"
        )

    return {
        "success": True,
        "inputs": {
            "city": actual_city,
            "soil_type": soil_type,
            "soil_type_display": soil_display,
            "N": N,
            "P": P,
            "K": K,
            "ph": ph,
            "temperature": temperature,
            "humidity": humidity,
            "rainfall": rainfall,
            "condition": condition,
        },
        "model_info": {
            "selected_model": selected_model_name,
            "note": model_note,
        },
        "top_3": top_3,
        "soil_advisory": {
            "soil_type": soil_display,
            "guidance": soil_guidance_text,
            "typical_dataset_crops": soil_crops_list,
            "disclaimer": soil_disclaimer,
        },
        "weather_advisory": {
            "city": actual_city,
            "temperature": temperature,
            "humidity": humidity,
            "rainfall": rainfall,
            "condition": condition,
            "advice": weather_advice_display,
        },
        "fertilizer_advisory": fertilizer,
        "summary_text": summary_text,
        "speech_text": speech_text,
    }


def recommend_crop(
    city: str,
    soil_type: str,
    N: float,
    P: float,
    K: float,
    ph: float,
    language: str = "English",
    weather_fetcher: Optional[Callable[[str], Union[Dict[str, Any], str]]] = None,
) -> str:
    """Backward-compatible wrapper returning formatted advisory text or an error string."""
    advisory = recommend_crop_advisory(
        city=city,
        soil_type=soil_type,
        N=N,
        P=P,
        K=K,
        ph=ph,
        language=language,
        weather_fetcher=weather_fetcher,
    )
    if not advisory.get("success"):
        return advisory.get("error", "❌ Unable to recommend crop.")
    return advisory["summary_text"]
