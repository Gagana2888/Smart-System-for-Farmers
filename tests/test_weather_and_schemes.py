"""Unit tests for weather farming advice and government scheme lookup."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import database.db as db_module
from backend.services.scheme_service import format_scheme, get_all_schemes, get_scheme_info
from backend.services.weather_service import generate_farming_advice


class TestWeatherAndSchemes(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._db_path = Path(self._tmpdir.name) / "test_farming.db"
        self._db_patch = patch.object(db_module, "DATABASE_PATH", self._db_path)
        self._db_patch.start()

    def tearDown(self):
        self._db_patch.stop()
        self._tmpdir.cleanup()

    def test_generate_farming_advice(self):
        self.assertIn("Avoid pesticide spraying", generate_farming_advice(25, 60, "light rain", 2.5))
        self.assertIn("irrigation", generate_farming_advice(38, 40, "clear sky", 0))
        self.assertIn("fungal", generate_farming_advice(28, 85, "cloudy", 0))
        self.assertIn("suitable", generate_farming_advice(26, 55, "clear sky", 0))

    def test_scheme_catalog_and_search(self):
        schemes = get_all_schemes()
        self.assertGreaterEqual(len(schemes), 10)

        schemes_kn = get_all_schemes("ಕನ್ನಡ")
        self.assertIn("ಪಿಎಂ-ಕಿಸಾನ್", schemes_kn[0]["name"])

        pm_kisan = get_scheme_info("How do I apply for PM Kisan?")
        self.assertIsNotNone(pm_kisan)
        self.assertIn("PM-KISAN", pm_kisan["name"])

        formatted = format_scheme(pm_kisan)
        self.assertIn("PM-KISAN", formatted)
        self.assertIn("https://", formatted)

        formatted_kn = format_scheme(pm_kisan, "ಕನ್ನಡ")
        self.assertIn("ಯೋಜನೆ:", formatted_kn)

        # Substring inside unrelated words must NOT match "aif"
        self.assertIsNone(get_scheme_info("I am waiting for my crops (waif)"))
        self.assertIsNone(get_scheme_info("unrelated random words xyz"))


if __name__ == "__main__":
    unittest.main()
