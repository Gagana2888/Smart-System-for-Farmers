"""Crop recommendation service backed by the trained ML model and live weather."""

from functools import lru_cache
from typing import Any, Callable, Dict, Optional, Union
import joblib
import pandas as pd

from backend.config import CROP_MODEL_PATH
from backend.services.speech_service import get_lang_code, translate_text
from backend.services.weather_service import get_weather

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
    """Load the saved scikit-learn crop recommendation model once."""
    if not CROP_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Crop model not found at {CROP_MODEL_PATH}. Run `py -m ml.train_crop_model`."
        )
    return joblib.load(CROP_MODEL_PATH)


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
    N: float,
    P: float,
    K: float,
    ph: float,
    language: str = "English",
    weather_fetcher: Callable[[str], Union[Dict[str, Any], str]] = get_weather,
    temperature: Optional[float] = None,
    humidity: Optional[float] = None,
    rainfall: Optional[float] = None,
    state: str = "",
) -> Dict[str, Any]:
    """Predict the best crop given soil nutrients, soil type, and city/state or manual weather."""
    cleaned_city = city.strip() if city else ""
    cleaned_state = state.strip() if state else ""
    if temperature is not None and humidity is not None and rainfall is not None:
        weather_data = {
            "city": cleaned_city or "Manual Input",
            "temperature": float(temperature),
            "humidity": float(humidity),
            "rainfall": float(rainfall),
        }
    else:
        weather_data = weather_fetcher(cleaned_city)
        if not isinstance(weather_data, dict):
            return {
                "success": False,
                "error": str(weather_data) if weather_data else "❌ Unable to retrieve weather information.",
            }

    temperature = float(weather_data["temperature"])
    humidity = float(weather_data["humidity"])
    rainfall = float(weather_data["rainfall"])

    model = load_crop_model()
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

    result = {
        "success": True,
        "recommended_crop": selected_crop,
        "recommended_crop_display": crop_display,
        "top_candidates": [
            {
                "crop": str(name),
                "crop_display": get_crop_display(str(name), language),
                "probability": round(float(prob), 4),
                "probability_pct": round(float(prob) * 100.0, 2),
                "soil_suitable": str(name).lower() in suitable_crops,
            }
            for name, prob in ranked_crops[:3]
        ],
        "soil_type": soil_type,
        "soil_type_display": soil_display,
        "soil_suitable": soil_suitable,
        "soil_note": soil_note,
        "suitable_crops_for_soil": [get_crop_display(c, language) for c in suitable_crops],
        "nutrients": {"N": N, "P": P, "K": K, "ph": ph},
        "weather": {
            "city": weather_data["city"],
            "state": cleaned_state,
            "temperature": temperature,
            "humidity": humidity,
            "rainfall": rainfall,
        },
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
