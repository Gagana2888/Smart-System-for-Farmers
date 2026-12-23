"""Unit tests for weather farming advice and government scheme lookup."""

import unittest

from backend.services.scheme_service import format_scheme, get_all_schemes, get_scheme_info
from backend.services.weather_service import generate_farming_advice


class TestWeatherAndSchemes(unittest.TestCase):
    def test_generate_farming_advice(self):
        self.assertIn("Avoid pesticide spraying", generate_farming_advice(25, 60, "light rain", 2.5))
        self.assertIn("irrigation", generate_farming_advice(38, 40, "clear sky", 0))
        self.assertIn("fungal", generate_farming_advice(28, 85, "cloudy", 0))
        self.assertIn("suitable", generate_farming_advice(26, 55, "clear sky", 0))

    def test_scheme_catalog_and_search(self):
        schemes = get_all_schemes()
        self.assertGreaterEqual(len(schemes), 10)

        pm_kisan = get_scheme_info("How do I apply for PM Kisan?")
        self.assertIsNotNone(pm_kisan)
        self.assertIn("PM-KISAN", pm_kisan["name"])

        formatted = format_scheme(pm_kisan)
        self.assertIn("PM-KISAN", formatted)
        self.assertIn("https://", formatted)

        self.assertIsNone(get_scheme_info("unrelated random words xyz"))


if __name__ == "__main__":
    unittest.main()
