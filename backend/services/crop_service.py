"""Crop recommendation service backed by the trained ML model and live weather."""

from functools import lru_cache
from typing import Any, Callable, Dict, Union
import joblib
import pandas as pd

from backend.config import CROP_MODEL_PATH
from backend.services.weather_service import get_weather

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

# Soil compatibility aligned with the 22 crop classes in Crop_recommendation.csv
SOIL_CROPS = {
    "Black Soil": ["cotton", "pigeonpeas", "maize", "blackgram", "mungbean", "chickpea"],
    "Red Soil": ["pigeonpeas", "maize", "cotton", "chickpea", "mango", "mothbeans"],
    "Red Loamy Soil": ["maize", "pigeonpeas", "cotton", "chickpea", "banana", "papaya"],
    "Laterite Soil": ["coffee", "coconut", "banana", "mango", "papaya"],
    "Alluvial Soil": ["rice", "maize", "jute", "banana", "lentil", "mungbean"],
    "Sandy Soil": ["watermelon", "muskmelon", "coconut", "mothbeans", "pomegranate"],
    "Clayey Soil": ["rice", "jute", "maize", "blackgram", "lentil"],
}


@lru_cache(maxsize=1)
def load_crop_model():
    """Load the saved scikit-learn crop recommendation model once."""
    if not CROP_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Crop model not found at {CROP_MODEL_PATH}. Run `python -m ml.train_crop_model`."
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
    soil_type = result["soil_type"]
    crop_title = result["recommended_crop"].title()

    if language == "ಕನ್ನಡ":
        return (
            f"🌾 ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ:\n\n"
            f"🌱 {crop_title}\n\n"
            f"🌱 ಮಣ್ಣಿನ ವಿಧ:\n"
            f"{soil_type}\n\n"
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
        f"🌾 Recommended Crop:\n\n"
        f"🌱 {crop_title}\n\n"
        f"🌱 Soil Type:\n"
        f"{soil_type}\n\n"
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
) -> Dict[str, Any]:
    """Predict the best crop given soil nutrients, soil type, and city weather."""
    weather_data = weather_fetcher(city)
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
        key=lambda item: item[1],
        reverse=True,
    )

    suitable_crops = SOIL_CROPS.get(soil_type, [])
    selected_crop = None
    for crop_name, _prob in ranked_crops:
        if crop_name.lower() in suitable_crops:
            selected_crop = str(crop_name)
            break

    if selected_crop is None:
        selected_crop = str(ranked_crops[0][0])

    result = {
        "success": True,
        "recommended_crop": selected_crop,
        "top_candidates": [
            {"crop": str(name), "probability": round(float(prob), 4)}
            for name, prob in ranked_crops[:3]
        ],
        "soil_type": soil_type,
        "nutrients": {"N": N, "P": P, "K": K, "ph": ph},
        "weather": {
            "city": weather_data["city"],
            "temperature": temperature,
            "humidity": humidity,
            "rainfall": rainfall,
        },
    }
    result["formatted_text"] = format_crop_summary(result, language)
    return result
