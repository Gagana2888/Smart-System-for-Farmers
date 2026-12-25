"""Weather lookup and farming advice generation using OpenWeatherMap."""

from typing import Any, Dict, Optional, Tuple, Union
import requests

from backend.config import get_openweather_api_key
from backend.services.city_service import extract_city

DEFAULT_HTTP_TIMEOUT = 3.0

KARNATAKA_COORDINATES = {
    "Bagalkot": (16.1725, 75.6557),
    "Ballari": (15.1394, 76.9214),
    "Belagavi": (15.8497, 74.4977),
    "Bangalore": (12.9700, 77.5900),
    "Bangalore Rural": (13.2847, 77.6100),
    "Bidar": (17.9150, 77.5300),
    "Chamarajanagar": (12.0516, 77.2865),
    "Chikkaballapur": (13.4355, 77.7315),
    "Chikkamagaluru": (13.3153, 75.7754),
    "Chitradurga": (14.2306, 76.3980),
    "Dakshina Kannada": (12.8438, 75.2480),
    "Mangalore": (12.9141, 74.8560),
    "Davanagere": (14.4663, 75.9218),
    "Dharwad": (15.4589, 75.0078),
    "Gadag": (15.4167, 75.6333),
    "Hassan": (13.0068, 76.1004),
    "Haveri": (14.7951, 75.3991),
    "Kalaburagi": (17.3297, 76.8343),
    "Kodagu": (12.3375, 75.8069),
    "Madikeri": (12.4244, 75.7382),
    "Kolar": (13.1367, 78.1297),
    "Koppal": (15.3500, 76.1500),
    "Mandya": (12.5222, 76.9000),
    "Mysore": (12.2958, 76.6394),
    "Raichur": (16.2120, 77.3439),
    "Ramanagara": (12.7150, 77.2800),
    "Shivamogga": (13.9299, 75.5681),
    "Tumakuru": (13.3409, 77.1010),
    "Udupi": (13.3409, 74.7421),
    "Uttara Kannada": (14.8194, 74.4978),
    "Karwar": (14.8167, 74.1297),
    "Vijayapura": (16.8302, 75.7100),
    "Yadgiri": (16.7700, 77.1300),
    "Vijayanagara": (15.2750, 76.4080),
    "Hospet": (15.2695, 76.3871),
}


def get_coordinates(
    city: str,
    timeout: float = DEFAULT_HTTP_TIMEOUT,
) -> Tuple[Optional[Tuple[float, float]], Optional[str]]:
    """Look up latitude/longitude from Karnataka presets or OpenWeather Geocoding."""
    cleaned_city = str(city).strip()
    canonical_city = extract_city(cleaned_city) or cleaned_city

    for location, coordinates in KARNATAKA_COORDINATES.items():
        if location.lower() in (cleaned_city.lower(), canonical_city.lower()):
            return coordinates, None

    api_key = get_openweather_api_key()
    if not api_key:
        return None, (
            "❌ OpenWeather API key is missing. "
            "Please set OPENWEATHER_API_KEY in .env or .streamlit/secrets.toml."
        )

    geocode_url = "https://api.openweathermap.org/geo/1.0/direct"
    params = {"q": f"{canonical_city},IN", "limit": 1, "appid": api_key}

    try:
        response = requests.get(geocode_url, params=params, timeout=min(3.0, float(timeout)))
        if response.status_code != 200:
            return None, f"❌ Location service error (HTTP {response.status_code}): {response.text}"
        geo_data = response.json()
    except requests.exceptions.Timeout:
        return None, "❌ Location service timed out. Please check your internet connection."
    except requests.exceptions.ConnectionError as exc:
        return None, f"❌ Could not connect to OpenWeather: {exc}"
    except Exception as exc:
        return None, f"❌ Location error: {exc}"

    if not geo_data:
        return None, f"❌ Location not found: {cleaned_city}"

    latitude = geo_data[0].get("lat")
    longitude = geo_data[0].get("lon")
    if latitude is None or longitude is None:
        return None, "❌ Invalid location data received."

    return (latitude, longitude), None


def generate_farming_advice(
    temperature: float,
    humidity: float,
    condition: str,
    rainfall: float,
) -> str:
    """Create practical farming guidance from current weather metrics."""
    condition_lower = str(condition).lower()

    if rainfall > 0 or "rain" in condition_lower:
        return "Rain is present. Avoid pesticide spraying and protect harvested crops."
    if temperature > 35:
        return "High temperature detected. Ensure proper irrigation for crops."
    if humidity > 70:
        return "Humidity is high. Monitor crops for fungal diseases."
    return "Weather conditions are generally suitable for farming activities."


def get_weather(
    city: str,
    timeout: float = DEFAULT_HTTP_TIMEOUT,
) -> Union[Dict[str, Any], str]:
    """Fetch current weather for a city with strict 3s HTTP timeout and farming advice."""
    if not city:
        return "❌ Please provide a city name."

    api_key = get_openweather_api_key()
    if not api_key:
        return (
            "❌ OpenWeather API key is missing. "
            "Please set OPENWEATHER_API_KEY in .env or .streamlit/secrets.toml."
        )

    capped_timeout = min(3.0, float(timeout))
    coordinates, error = get_coordinates(city, timeout=capped_timeout)
    if error:
        return error

    latitude, longitude = coordinates
    weather_url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"lat": latitude, "lon": longitude, "appid": api_key, "units": "metric"}

    try:
        response = requests.get(weather_url, params=params, timeout=capped_timeout)
        if response.status_code != 200:
            if response.status_code == 401:
                return "❌ Invalid OpenWeather API key. Please check your configuration."
            if response.status_code == 404:
                return f"❌ Weather information not found for {city}."
            return f"❌ Weather service error (HTTP {response.status_code}): {response.text}"
        data = response.json()
    except requests.exceptions.Timeout:
        return "❌ Weather service timed out. Please check your internet connection."
    except requests.exceptions.ConnectionError as exc:
        return f"❌ Could not connect to OpenWeather: {exc}"
    except requests.exceptions.RequestException as exc:
        return f"❌ Weather request failed: {exc}"
    except Exception as exc:
        return f"❌ Unexpected weather error: {exc}"

    try:
        temperature = data["main"]["temp"]
        humidity = data["main"]["humidity"]
        condition = data["weather"][0]["description"]
        wind_speed = data.get("wind", {}).get("speed", 0)
        rainfall = data.get("rain", {}).get("1h", 0)
        actual_city = data.get("name", city)
    except (KeyError, TypeError):
        return "❌ OpenWeather returned incomplete weather information."

    advice = generate_farming_advice(temperature, humidity, condition, rainfall)

    return {
        "city": actual_city,
        "temperature": temperature,
        "condition": condition,
        "humidity": humidity,
        "wind_speed": wind_speed,
        "rainfall": rainfall,
        "advice": advice,
    }
