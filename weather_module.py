import os
import requests

try:
    import streamlit as st
except ImportError:
    st = None


# ============================================================
# OPENWEATHER API KEY
# ============================================================

API_KEY = None

# First try Streamlit secrets
if st is not None:
    try:
        API_KEY = st.secrets["openweathermap"]["api_key"]
    except Exception:
        API_KEY = None

# If secrets.toml is not available, try environment variable
if not API_KEY:
    API_KEY = os.getenv("OPENWEATHER_API_KEY")


# ============================================================
# KARNATAKA COORDINATES
# ============================================================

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
    "Hospet": (15.2695, 76.3871)
}


# ============================================================
# FIND COORDINATES
# ============================================================

def get_coordinates(city):

    city = str(city).strip()

    # Check known Karnataka locations first
    for location, coordinates in KARNATAKA_COORDINATES.items():

        if location.lower() == city.lower():
            return coordinates, None


    # If not found, use OpenWeather Geocoding
    if not API_KEY:

        return None, (
            "❌ OpenWeather API key is missing. "
            "Please check .streamlit/secrets.toml."
        )


    geocode_url = "https://api.openweathermap.org/geo/1.0/direct"

    params = {
        "q": f"{city},IN",
        "limit": 1,
        "appid": API_KEY
    }


    try:

        response = requests.get(
            geocode_url,
            params=params,
            timeout=15
        )

        # Show useful API error
        if response.status_code != 200:

            return None, (
                f"❌ Location service error "
                f"(HTTP {response.status_code}): "
                f"{response.text}"
            )


        geo_data = response.json()


    except requests.exceptions.Timeout:

        return None, (
            "❌ Location service timed out. "
            "Please check your internet connection."
        )


    except requests.exceptions.ConnectionError as e:

        return None, (
            f"❌ Could not connect to OpenWeather: {e}"
        )


    except Exception as e:

        return None, (
            f"❌ Location error: {e}"
        )


    if not geo_data:

        return None, f"❌ Location not found: {city}"


    latitude = geo_data[0].get("lat")
    longitude = geo_data[0].get("lon")


    if latitude is None or longitude is None:

        return None, "❌ Invalid location data received."


    return (latitude, longitude), None


# ============================================================
# FARMING ADVICE
# ============================================================

def generate_farming_advice(
    temperature,
    humidity,
    condition,
    rainfall
):

    condition_lower = condition.lower()


    if rainfall > 0 or "rain" in condition_lower:

        return (
            "Rain is present. Avoid pesticide spraying "
            "and protect harvested crops."
        )


    if temperature > 35:

        return (
            "High temperature detected. "
            "Ensure proper irrigation for crops."
        )


    if humidity > 70:

        return (
            "Humidity is high. "
            "Monitor crops for fungal diseases."
        )


    return (
        "Weather conditions are generally suitable "
        "for farming activities."
    )


# ============================================================
# GET WEATHER
# ============================================================

def get_weather(city):

    if not city:

        return "❌ Please provide a city name."


    if not API_KEY:

        return (
            "❌ OpenWeather API key is missing. "
            "Please check .streamlit/secrets.toml."
        )


    # --------------------------------------------------------
    # GET COORDINATES
    # --------------------------------------------------------

    coordinates, error = get_coordinates(city)


    if error:

        return error


    latitude, longitude = coordinates


    # --------------------------------------------------------
    # WEATHER API
    # --------------------------------------------------------

    weather_url = (
        "https://api.openweathermap.org/data/2.5/weather"
    )


    params = {

        "lat": latitude,
        "lon": longitude,
        "appid": API_KEY,
        "units": "metric"

    }


    try:

        response = requests.get(
            weather_url,
            params=params,
            timeout=15
        )


        # ----------------------------------------------------
        # API ERROR
        # ----------------------------------------------------

        if response.status_code != 200:

            if response.status_code == 401:

                return (
                    "❌ Invalid OpenWeather API key. "
                    "Please check your API key in secrets.toml."
                )


            if response.status_code == 404:

                return (
                    f"❌ Weather information not found "
                    f"for {city}."
                )


            return (
                f"❌ Weather service error "
                f"(HTTP {response.status_code}): "
                f"{response.text}"
            )


        # ----------------------------------------------------
        # READ RESPONSE
        # ----------------------------------------------------

        data = response.json()


    except requests.exceptions.Timeout:

        return (
            "❌ Weather service timed out. "
            "Please check your internet connection."
        )


    except requests.exceptions.ConnectionError as e:

        return (
            f"❌ Could not connect to OpenWeather: {e}"
        )


    except requests.exceptions.RequestException as e:

        return (
            f"❌ Weather request failed: {e}"
        )


    except Exception as e:

        return (
            f"❌ Unexpected weather error: {e}"
        )


    # --------------------------------------------------------
    # EXTRACT WEATHER DATA
    # --------------------------------------------------------

    try:

        temperature = data["main"]["temp"]

        humidity = data["main"]["humidity"]

        condition = data["weather"][0]["description"]

        wind_speed = data.get(
            "wind",
            {}
        ).get(
            "speed",
            0
        )

        rainfall = data.get(
            "rain",
            {}
        ).get(
            "1h",
            0
        )

        actual_city = data.get(
            "name",
            city
        )


    except (KeyError, TypeError):

        return (
            "❌ OpenWeather returned incomplete "
            "weather information."
        )


    # --------------------------------------------------------
    # FARMING ADVICE
    # --------------------------------------------------------

    advice = generate_farming_advice(
        temperature,
        humidity,
        condition,
        rainfall
    )


    # --------------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------------

    return {

        "city": actual_city,

        "temperature": temperature,

        "condition": condition,

        "humidity": humidity,

        "wind_speed": wind_speed,

        "rainfall": rainfall,

        "advice": advice

    }