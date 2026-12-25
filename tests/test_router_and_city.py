"""Unit tests for intent routing and city extraction services."""

import unittest

from backend.services.city_service import extract_city
from backend.services.router_service import detect_intent


class TestRouterAndCity(unittest.TestCase):
    def test_detect_intent_weather(self):
        self.assertEqual(detect_intent("What is the weather in Mysore today?"), "weather")
        self.assertEqual(detect_intent("Will it rain tomorrow?"), "weather")

    def test_detect_intent_crop(self):
        self.assertEqual(detect_intent("Which crop should I grow?"), "crop")
        self.assertEqual(detect_intent("Best crop for black soil"), "crop")

    def test_detect_intent_scheme(self):
        self.assertEqual(detect_intent("Tell me about PM Kisan scheme"), "scheme")
        self.assertEqual(detect_intent("I need a subsidy for farming"), "scheme")
        self.assertEqual(detect_intent("soil health card"), "scheme")
        self.assertEqual(detect_intent("crop insurance"), "scheme")

    def test_detect_intent_general(self):
        self.assertEqual(detect_intent("Hello there"), "general")
        self.assertEqual(detect_intent(""), "general")

    def test_extract_city_exact_and_aliases(self):
        self.assertEqual(extract_city("Weather in Bengaluru today"), "Bangalore")
        self.assertEqual(extract_city("Will it rain in Bangalore Rural?"), "Bangalore Rural")
        self.assertEqual(extract_city("Temperature in Mysuru"), "Mysore")

    def test_extract_city_fuzzy(self):
        self.assertEqual(extract_city("Weather in Bengluru"), "Bangalore")
        self.assertIsNone(extract_city("How is the weather?"))

    def test_extract_city_no_common_word_false_positives(self):
        self.assertIsNone(extract_city("Will it rain more today?"))
        self.assertIsNone(extract_city("What is the weather? I have more questions"))
        self.assertIsNone(extract_city("Any weather update for solar farm?"))


if __name__ == "__main__":
    unittest.main()
