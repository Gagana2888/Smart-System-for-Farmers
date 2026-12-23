from query_router import detect_intent
from weather_module import get_weather
from utils import extract_city

query = input("Ask something: ")

intent = detect_intent(query)

if intent == "weather":

    city = extract_city(query)

    if city:
        response = get_weather(city)
        print(response)

    else:
        print("City not detected.")

else:
    print("Other module coming soon.")