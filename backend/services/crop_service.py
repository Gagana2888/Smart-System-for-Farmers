"""Crop recommendation service backed by the trained ML model and resilient weather."""

from functools import lru_cache
import logging
from typing import Any, Callable, Dict, Optional, Union
import joblib
import pandas as pd

from backend.config import CROP_MODEL_PATH
from backend.services.speech_service import get_lang_code, translate_text
from backend.services.weather_service import get_weather

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

# Soil compatibility aligned with the 22 crop classes in Crop_recommendation.csv
# Kept as a separate advisory layer (never overrides the ML model's top ranking).
SOIL_CROPS = {
    "Black Soil": ["cotton", "pigeonpeas", "chickpea", "maize", "blackgram", "mungbean"],
    "Red Soil": ["pigeonpeas", "maize", "cotton", "chickpea", "mango", "mothbeans", "pomegranate"],
    "Red Loamy Soil": ["maize", "pigeonpeas", "cotton", "chickpea", "banana", "papaya", "mango"],
    "Laterite Soil": ["coffee", "coconut", "banana", "mango", "papaya"],
    "Alluvial Soil": ["rice", "maize", "jute", "banana", "lentil", "mungbean", "blackgram"],
    "Sandy Soil": ["watermelon", "muskmelon", "coconut", "mothbeans", "pomegranate"],
    "Clayey Soil": ["rice", "jute", "maize", "blackgram", "lentil"],
}

# Sensible NPK/pH defaults by soil type for Basic Mode when user omits detailed lab nutrients
SOIL_NUTRIENT_DEFAULTS = {
    "Black Soil": {"N": 65.0, "P": 45.0, "K": 45.0, "ph": 7.2},
    "Red Soil": {"N": 45.0, "P": 42.0, "K": 38.0, "ph": 6.4},
    "Red Loamy Soil": {"N": 60.0, "P": 48.0, "K": 45.0, "ph": 6.5},
    "Laterite Soil": {"N": 80.0, "P": 32.0, "K": 35.0, "ph": 5.6},
    "Alluvial Soil": {"N": 85.0, "P": 48.0, "K": 45.0, "ph": 6.7},
    "Sandy Soil": {"N": 90.0, "P": 25.0, "K": 48.0, "ph": 6.5},
    "Clayey Soil": {"N": 82.0, "P": 46.0, "K": 40.0, "ph": 6.4},
}

# Seasonal regional climate defaults when live weather is unavailable or Basic Mode omits weather
SEASON_CLIMATE_DEFAULTS = {
    "Kharif": {"temperature": 27.0, "humidity": 80.0, "rainfall": 165.0},
    "Rabi": {"temperature": 21.0, "humidity": 56.0, "rainfall": 45.0},
    "Zaid": {"temperature": 31.0, "humidity": 52.0, "rainfall": 30.0},
    "Whole Year": {"temperature": 25.5, "humidity": 76.0, "rainfall": 135.0},
}

CROP_AGRONOMY_INFO = {
    "rice": ("Kharif", "High (1200–1500 mm)", "4.0–6.0 t/ha with standing moisture"),
    "maize": ("Kharif / Rabi", "Moderate (500–800 mm)", "4.5–6.5 t/ha in well-drained loam"),
    "chickpea": ("Rabi", "Low (300–450 mm)", "1.5–2.2 t/ha in cool dry season"),
    "kidneybeans": ("Kharif / Rabi", "Moderate (450–600 mm)", "1.4–2.0 t/ha in mild climate"),
    "pigeonpeas": ("Kharif", "Low–Moderate (600–750 mm)", "1.2–1.8 t/ha rainfed pulse"),
    "mothbeans": ("Kharif", "Very Low (250–400 mm)", "0.7–1.1 t/ha drought-hardy crop"),
    "mungbean": ("Kharif / Zaid", "Low (350–500 mm)", "0.9–1.3 t/ha short-duration pulse"),
    "blackgram": ("Kharif / Rabi", "Low–Moderate (400–600 mm)", "0.9–1.4 t/ha nitrogen-fixing pulse"),
    "lentil": ("Rabi", "Low (300–450 mm)", "1.1–1.6 t/ha cool-season pulse"),
    "pomegranate": ("Whole Year", "Low–Moderate (500–750 mm)", "10–15 t/ha with drip irrigation"),
    "banana": ("Whole Year", "High (1200–1800 mm)", "35–50 t/ha in fertile moist soil"),
    "mango": ("Whole Year", "Moderate (750–1200 mm)", "8–12 t/ha orchard fruit crop"),
    "grapes": ("Rabi / Whole Year", "Moderate (500–700 mm)", "20–28 t/ha in well-drained soil"),
    "watermelon": ("Zaid", "Moderate (400–600 mm)", "25–35 t/ha in warm sandy loam"),
    "muskmelon": ("Zaid", "Low–Moderate (350–550 mm)", "15–22 t/ha in warm dry weather"),
    "apple": ("Whole Year (Temperate)", "Moderate (900–1200 mm)", "12–18 t/ha in cool highlands"),
    "orange": ("Whole Year", "Moderate (700–1000 mm)", "12–18 t/ha in well-drained loam"),
    "papaya": ("Whole Year", "Moderate (800–1200 mm)", "40–60 t/ha in frost-free regions"),
    "coconut": ("Whole Year", "High (1200–2000 mm)", "80–120 nuts/palm/yr in coastal/laterite"),
    "cotton": ("Kharif", "Moderate (650–950 mm)", "2.0–3.0 t/ha seed cotton in black soil"),
    "jute": ("Kharif", "High (1200–1800 mm)", "2.5–3.2 t/ha fiber in humid alluvium"),
    "coffee": ("Whole Year", "High (1500–2200 mm)", "0.9–1.5 t/ha clean beans under shade"),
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


def get_crop_display(crop_name: str, language: str = "English") -> str:
    """Return localized crop name for English or Kannada."""
    if language == "ಕನ್ನಡ":
        return CROP_NAMES_KN.get(crop_name.lower(), crop_name.title())
    return crop_name.title()


def get_soil_display(soil_type: str, language: str = "English") -> str:
    """Return localized soil name for English or Kannada."""
    if language == "ಕನ್ನಡ":
        return SOIL_NAMES_KN.get(soil_type, soil_type)
    return soil_type


@lru_cache(maxsize=1)
def load_crop_model():
    """Load the saved scikit-learn crop recommendation model once, retraining safely if needed."""
    if not CROP_MODEL_PATH.exists():
        from ml.train_crop_model import train_and_save_model
        logger.warning("Crop model missing at %s; retraining automatically.", CROP_MODEL_PATH)
        train_and_save_model()
    try:
        return joblib.load(CROP_MODEL_PATH)
    except Exception as exc:
        logger.warning("Failed to unpickle crop model (%s); retraining.", exc)
        from ml.train_crop_model import train_and_save_model
        train_and_save_model()
        return joblib.load(CROP_MODEL_PATH)


# Preload and cache crop model once at module startup for millisecond inference
try:
    _PRELOADED_MODEL = load_crop_model()
except Exception as _preload_exc:  # pragma: no cover - defensive startup guard
    logger.warning("Deferred crop model loading due to startup error: %s", _preload_exc)
    _PRELOADED_MODEL = None


def format_crop_summary(result: Dict[str, Any], language: str = "English") -> str:
    """Format a structured crop recommendation into a readable summary."""
    n_val = result["nutrients"]["N"]
    p_val = result["nutrients"]["P"]
    k_val = result["nutrients"]["K"]
    ph_val = result["nutrients"]["ph"]
    temp = result["weather"]["temperature"]
    hum = result["weather"]["humidity"]
    rain = result["weather"]["rainfall"]
    soil_display = get_soil_display(result["soil_type"], language)
    crop_display = get_crop_display(result["recommended_crop"], language)
    soil_note = result.get("soil_note", "")

    if language == "ಕನ್ನಡ":
        return (
            f"🌾 ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ: {crop_display}\n\n"
            f"🌱 ಮಣ್ಣಿನ ವಿಧ: {soil_display}\n"
            f"{soil_note}\n\n"
            f"📊 ಆಧಾರಿತ ಮಾಹಿತಿ:\n"
            f"• ಸಾರಜನಕ (N): {n_val}\n"
            f"• ರಂಜಕ (P): {p_val}\n"
            f"• ಪೊಟ್ಯಾಸಿಯಮ್ (K): {k_val}\n"
            f"• ಮಣ್ಣಿನ pH: {ph_val}\n"
            f"• ತಾಪಮಾನ: {temp}°C\n"
            f"• ತೇವಾಂಶ: {hum}%\n"
            f"• ಮಳೆ: {rain} mm"
        )

    return (
        f"🌾 Recommended Crop: {crop_display}\n\n"
        f"🌱 Soil Type: {soil_display}\n"
        f"{soil_note}\n\n"
        f"📊 Based on:\n"
        f"• Nitrogen: {n_val}\n"
        f"• Phosphorus: {p_val}\n"
        f"• Potassium: {k_val}\n"
        f"• Soil pH: {ph_val}\n"
        f"• Temperature: {temp}°C\n"
        f"• Humidity: {hum}%\n"
        f"• Rainfall: {rain} mm"
    )


def recommend_crop(
    city: str,
    soil_type: str,
    N: Optional[float] = None,
    P: Optional[float] = None,
    K: Optional[float] = None,
    ph: Optional[float] = None,
    language: str = "English",
    weather_fetcher: Callable[[str], Union[Dict[str, Any], str]] = get_weather,
    temperature: Optional[float] = None,
    humidity: Optional[float] = None,
    rainfall: Optional[float] = None,
    state: str = "",
    season: str = "",
    mode: str = "advanced",
) -> Dict[str, Any]:
    """Predict top-3 suitable crops from soil nutrients, soil type, and live or fallback weather."""
    cleaned_city = city.strip() if city else ""
    cleaned_state = state.strip() if state else ""
    cleaned_season = season.strip() if season else "Kharif"

    soil_defaults = SOIL_NUTRIENT_DEFAULTS.get(
        soil_type, {"N": 60.0, "P": 45.0, "K": 42.0, "ph": 6.5}
    )
    n_val = float(N) if N is not None else soil_defaults["N"]
    p_val = float(P) if P is not None else soil_defaults["P"]
    k_val = float(K) if K is not None else soil_defaults["K"]
    ph_val = float(ph) if ph is not None else soil_defaults["ph"]

    weather_source = "manual"
    weather_note = ""

    if temperature is not None and humidity is not None and rainfall is not None:
        weather_data = {
            "city": cleaned_city or cleaned_state or "Manual Input",
            "temperature": float(temperature),
            "humidity": float(humidity),
            "rainfall": float(rainfall),
        }
    else:
        try:
            fetched = weather_fetcher(cleaned_city) if cleaned_city else "No city provided"
        except Exception as exc:
            logger.warning("Weather lookup failed for %r (%s); using regional fallback.", cleaned_city, exc)
            fetched = str(exc)
        if isinstance(fetched, dict):
            weather_data = fetched
            weather_source = "live"
            # OpenWeather current weather often reports 0 mm 1h rain; blend seasonal baseline if Basic Mode
            if mode == "basic" and float(weather_data.get("rainfall", 0)) == 0.0:
                season_base = SEASON_CLIMATE_DEFAULTS.get(
                    cleaned_season, SEASON_CLIMATE_DEFAULTS["Kharif"]
                )
                weather_data["rainfall"] = season_base["rainfall"]
        else:
            season_base = SEASON_CLIMATE_DEFAULTS.get(
                cleaned_season, SEASON_CLIMATE_DEFAULTS["Kharif"]
            )
            weather_source = "regional_fallback"
            weather_note = (
                f"Using regional {cleaned_season} climate baseline "
                f"({season_base['temperature']}°C, {season_base['humidity']}% humidity, "
                f"{season_base['rainfall']} mm rainfall) because live OpenWeather lookup "
                f"was unavailable."
            )
            weather_data = {
                "city": cleaned_city or cleaned_state or "Regional Baseline",
                "temperature": season_base["temperature"],
                "humidity": season_base["humidity"],
                "rainfall": season_base["rainfall"],
            }

    temperature_val = float(weather_data["temperature"])
    humidity_val = float(weather_data["humidity"])
    rainfall_val = float(weather_data["rainfall"])

    model = load_crop_model()
    input_df = pd.DataFrame(
        [[n_val, p_val, k_val, temperature_val, humidity_val, ph_val, rainfall_val]],
        columns=FEATURE_COLUMNS,
    )

    probabilities = model.predict_proba(input_df)[0]
    crop_names = model.classes_
    ranked_crops = sorted(
        zip(crop_names, probabilities),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    # Never override the ML model's top prediction; report soil suitability separately.
    selected_crop = str(ranked_crops[0][0])
    suitable_crops = SOIL_CROPS.get(soil_type, [])
    soil_suitable = selected_crop.lower() in suitable_crops
    soil_display = get_soil_display(soil_type, language)
    crop_display = get_crop_display(selected_crop, language)

    if language == "ಕನ್ನಡ":
        soil_note = (
            f"✅ ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ: {soil_display} {crop_display} ಬೆಳೆಗೆ ಸಾಮಾನ್ಯವಾಗಿ ಸೂಕ್ತವಾಗಿದೆ."
            if soil_suitable
            else f"ℹ️ ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ: {soil_display} ಈ ಬೆಳೆಗೆ ಪ್ರಾಥಮಿಕ ಹೊಂದಾಣಿಕೆಯಲ್ಲಿಲ್ಲ; ಸ್ಥಳೀಯ ಕೃಷಿ ಸಲಹೆ ಪಡೆಯಿರಿ."
        )
    else:
        soil_note = (
            f"✅ General guidance: {soil_display} commonly supports {crop_display}."
            if soil_suitable
            else f"ℹ️ General guidance: {soil_display} is not listed as a primary match for {crop_display}; verify local suitability."
        )

    top_candidates = []
    for name, prob in ranked_crops[:3]:
        cname = str(name)
        ideal_season, water_req, yield_tip = CROP_AGRONOMY_INFO.get(
            cname.lower(),
            ("Seasonal", "Moderate", "Consult local KVK for expected regional yield"),
        )
        top_candidates.append(
            {
                "crop": cname,
                "crop_display": get_crop_display(cname, language),
                "probability": round(float(prob), 4),
                "probability_pct": round(float(prob) * 100.0, 2),
                "soil_suitable": cname.lower() in suitable_crops,
                "ideal_season": ideal_season,
                "water_requirement": water_req,
                "yield_guidance": yield_tip,
            }
        )

    result = {
        "success": True,
        "mode": mode,
        "season": cleaned_season,
        "recommended_crop": selected_crop,
        "recommended_crop_display": crop_display,
        "top_candidates": top_candidates,
        "top_crops": top_candidates,
        "soil_type": soil_type,
        "soil_type_display": soil_display,
        "soil_suitable": soil_suitable,
        "soil_note": soil_note,
        "suitable_crops_for_soil": [get_crop_display(c, language) for c in suitable_crops],
        "nutrients": {"N": n_val, "P": p_val, "K": k_val, "ph": ph_val},
        "weather": {
            "city": weather_data["city"],
            "state": cleaned_state,
            "temperature": temperature_val,
            "humidity": humidity_val,
            "rainfall": rainfall_val,
            "source": weather_source,
        },
        "weather_note": weather_note,
        "location": {
            "city": cleaned_city or weather_data["city"],
            "state": cleaned_state,
        },
    }
    summary = format_crop_summary(result, language)
    lang_code = get_lang_code(language)
    if lang_code not in ("en", "kn"):
        translated, _ = translate_text(summary, source="en", target=lang_code)
        summary = translated
    result["formatted_text"] = summary
    return result
