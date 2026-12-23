"""Integration tests for crop recommendation and Starlette API endpoints."""

import unittest
from starlette.testclient import TestClient

from backend.main import app
from backend.services.crop_service import recommend_crop


class TestCropAndAPI(unittest.TestCase):
    def test_recommend_crop_with_mocked_weather(self):
        fake_weather = lambda _city: {
            "city": "Mysore",
            "temperature": 24.0,
            "humidity": 80.0,
            "rainfall": 200.0,
            "condition": "light rain",
            "wind_speed": 3.0,
            "advice": "Rain is present.",
        }

        res = recommend_crop(
            city="Mysore",
            soil_type="Alluvial Soil",
            N=90,
            P=42,
            K=43,
            ph=6.5,
            language="English",
            weather_fetcher=fake_weather,
        )
        self.assertTrue(res["success"])
        self.assertTrue(res["recommended_crop"])
        self.assertIn("Recommended Crop", res["formatted_text"])

    def test_api_health_schemes_and_advisory(self):
        with TestClient(app) as client:
            health = client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json(), {"status": "ok"})

            schemes = client.get("/api/schemes")
            self.assertEqual(schemes.status_code, 200)
            payload = schemes.json()
            self.assertGreaterEqual(len(payload["schemes"]), 10)
            self.assertIn("myscheme.gov.in", payload["live_portal_url"])

            advisory = client.post(
                "/api/advisory",
                json={
                    "query": "Tell me about PM Kisan",
                    "language": "English",
                    "include_audio": False,
                },
            )
            self.assertEqual(advisory.status_code, 200)
            adv_data = advisory.json()
            self.assertTrue(adv_data["success"])
            self.assertEqual(adv_data["data"]["intent"], "scheme")


if __name__ == "__main__":
    unittest.main()
