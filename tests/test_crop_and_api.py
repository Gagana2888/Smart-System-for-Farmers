"""Integration tests for crop recommendation and Starlette API endpoints."""

import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from starlette.testclient import TestClient

import database.db as db_module
from backend.main import app
from backend.services.crop_service import recommend_crop
from backend.services.speech_service import (
    clean_text_for_tts,
    get_lang_code,
    needs_translation_to_english,
)


class TestCropAndAPI(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._db_path = Path(self._tmpdir.name) / "test_farming.db"
        self._db_patch = patch.object(db_module, "DATABASE_PATH", self._db_path)
        self._db_patch.start()

    def tearDown(self):
        self._db_patch.stop()
        self._tmpdir.cleanup()

    def test_recommend_crop_with_mocked_weather_and_no_override(self):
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
            soil_type="Sandy Soil",  # Intentionally mismatched with likely top crop (rice)
            N=90,
            P=42,
            K=43,
            ph=6.5,
            language="English",
            weather_fetcher=fake_weather,
        )
        self.assertTrue(res["success"])
        self.assertEqual(len(res["top_candidates"]), 3)
        # Top ML prediction must not be overridden by soil_type
        self.assertEqual(res["recommended_crop"], res["top_candidates"][0]["crop"])
        self.assertIn("probability_pct", res["top_candidates"][0])
        self.assertIn("Recommended Crop", res["formatted_text"])

        res_kn = recommend_crop(
            city="Mysore",
            soil_type="Alluvial Soil",
            N=90,
            P=42,
            K=43,
            ph=6.5,
            language="ಕನ್ನಡ",
            weather_fetcher=fake_weather,
        )
        self.assertTrue(res_kn["success"])
        self.assertIn("ಮೆಕ್ಕಲು ಮಣ್ಣು", res_kn["soil_type_display"])
        self.assertIn("ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ", res_kn["formatted_text"])

    def test_needs_translation_skips_ascii(self):
        self.assertFalse(needs_translation_to_english("PM Kisan", "ಕನ್ನಡ"))
        self.assertTrue(needs_translation_to_english("ಮೈಸೂರು ಹವಾಮಾನ", "ಕನ್ನಡ"))
        self.assertFalse(needs_translation_to_english("ಮೈಸೂರು", "English"))

    def test_clean_text_for_tts_strips_notes_disclaimers_and_markdown(self):
        sample = (
            "## Crop Advice\n"
            "**Keep leaves dry** and apply *neem oil* (3 ml/L).\n"
            "Note: This screening uses on-device OpenCV heuristics.\n"
            "Disclaimer: Consult your local KVK.\n"
            "Tip: Always spray in the morning.\n"
            "🔗 Official details / application: https://pmkisan.gov.in/\n"
            "ಗಮನಿಸಿ: ಇದು ಸಾಮಾನ್ಯ ಸಲಹೆ ಮಾತ್ರ.\n"
            "नोट: यह केवल सामान्य सलाह है।"
        )
        cleaned = clean_text_for_tts(sample)
        self.assertIn("Crop Advice", cleaned)
        self.assertIn("Keep leaves dry and apply neem oil (3 ml/L)", cleaned)
        self.assertNotIn("Note:", cleaned)
        self.assertNotIn("OpenCV heuristics", cleaned)
        self.assertNotIn("Disclaimer:", cleaned)
        self.assertNotIn("Tip:", cleaned)
        self.assertNotIn("https://", cleaned)
        self.assertNotIn("ಗಮನಿಸಿ", cleaned)
        self.assertNotIn("नोट", cleaned)
        self.assertNotIn("**", cleaned)
        self.assertNotIn("##", cleaned)

    def test_all_17_language_codes_supported(self):
        expected = {
            "English": "en",
            "हिन्दी": "hi",
            "অসমীয়া": "as",
            "বাংলা": "bn",
            "ગુજરાતી": "gu",
            "ಕನ್ನಡ": "kn",
            "کٲشُر": "ks",
            "कोंकणी": "gom",
            "മലയാളം": "ml",
            "मराठी": "mr",
            "नेपाली": "ne",
            "ଓଡ଼ିଆ": "or",
            "ਪੰਜਾਬੀ": "pa",
            "संस्कृतम्": "sa",
            "தமிழ்": "ta",
            "తెలుగు": "te",
            "اردو": "ur",
        }
        for label, code in expected.items():
            self.assertEqual(get_lang_code(label), code)

    def test_api_health_schemes_advisory_cors_and_validation(self):
        with TestClient(app) as client:
            health = client.get("/health", headers={"Origin": "http://localhost:3000"})
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json(), {"status": "ok"})
            self.assertEqual(
                health.headers.get("access-control-allow-origin"),
                "http://localhost:3000",
            )
            self.assertIsNone(health.headers.get("access-control-allow-credentials"))

            # Disallowed origin should not be reflected
            bad_origin = client.get("/health", headers={"Origin": "https://evil.example"})
            self.assertIsNone(bad_origin.headers.get("access-control-allow-origin"))

            # Schemes in English and Kannada
            schemes_en = client.get("/api/schemes", params={"language": "English"})
            self.assertEqual(schemes_en.status_code, 200)
            payload_en = schemes_en.json()
            self.assertGreaterEqual(len(payload_en["schemes"]), 10)
            self.assertIn("myscheme.gov.in", payload_en["live_portal_url"])

            schemes_kn = client.get("/api/schemes", params={"language": "ಕನ್ನಡ"})
            self.assertEqual(schemes_kn.status_code, 200)
            self.assertIn("ಪಿಎಂ-ಕಿಸಾನ್", schemes_kn.json()["schemes"][0]["name"])

            # Advisory routing + echoed query
            advisory = client.post(
                "/api/advisory",
                json={
                    "query": "  Tell me about PM Kisan  ",
                    "language": "English",
                    "include_audio": False,
                },
            )
            self.assertEqual(advisory.status_code, 200)
            adv_data = advisory.json()
            self.assertTrue(adv_data["success"])
            self.assertEqual(adv_data["data"]["intent"], "scheme")
            self.assertEqual(adv_data["data"]["query"], "Tell me about PM Kisan")

            # Whitespace-only query must fail validation with 422
            empty_adv = client.post(
                "/api/advisory",
                json={"query": "   ", "language": "English", "include_audio": False},
            )
            self.assertEqual(empty_adv.status_code, 422)

            # History endpoint returns logged advisory query from isolated temp DB
            hist = client.get("/api/advisory/history", params={"limit": 5})
            self.assertEqual(hist.status_code, 200)
            self.assertEqual(len(hist.json()["history"]), 1)

            # Fuzzy false positive must not detect city
            weather = client.post(
                "/api/weather/query",
                json={
                    "query": "Will it rain more today?",
                    "language": "English",
                    "include_audio": False,
                },
            )
            self.assertEqual(weather.status_code, 200)
            self.assertFalse(weather.json()["success"])
            self.assertEqual(weather.json()["message"], "city_not_detected")

            # Manual climate values + state on /api/crop/recommend work without OpenWeather key
            crop_manual = client.post(
                "/api/crop/recommend",
                json={
                    "city": "Mysore",
                    "state": "Karnataka",
                    "soil_type": "Alluvial Soil",
                    "N": 90,
                    "P": 42,
                    "K": 43,
                    "ph": 6.5,
                    "temperature": 24.0,
                    "humidity": 82.0,
                    "rainfall": 200.0,
                    "language": "English",
                    "include_audio": False,
                },
            )
            self.assertEqual(crop_manual.status_code, 200)
            self.assertTrue(crop_manual.json()["success"])
            self.assertEqual(len(crop_manual.json()["data"]["top_candidates"]), 3)
            self.assertEqual(crop_manual.json()["data"]["location"]["state"], "Karnataka")

            # Bare city name must be accepted as a weather query (never 'not_weather_query')
            bare_city = client.post(
                "/api/weather/query",
                json={
                    "query": "Bengaluru",
                    "language": "English",
                    "include_audio": False,
                },
            )
            self.assertEqual(bare_city.status_code, 200)
            self.assertNotEqual(bare_city.json().get("message"), "not_weather_query")
            self.assertNotEqual(bare_city.json().get("message"), "city_not_detected")

            # Kiosk status & stop endpoints work cleanly without grabbing webcam
            kiosk_st = client.get("/api/kiosk/status")
            self.assertEqual(kiosk_st.status_code, 200)
            self.assertIn("running", kiosk_st.json())
            kiosk_stop = client.post("/api/kiosk/stop")
            self.assertEqual(kiosk_stop.status_code, 200)
            self.assertFalse(kiosk_stop.json()["running"])

            # Security response headers present on API responses
            self.assertEqual(health.headers.get("x-content-type-options"), "nosniff")
            self.assertEqual(health.headers.get("x-frame-options"), "DENY")
            self.assertEqual(
                health.headers.get("referrer-policy"),
                "strict-origin-when-cross-origin",
            )

            # POST /api/vision/analyze with synthetic green leaf image
            leaf_img = np.full((120, 120, 3), (45, 165, 55), dtype=np.uint8)
            ok, buf = cv2.imencode(".jpg", leaf_img)
            self.assertTrue(ok)
            b64_leaf = base64.b64encode(buf.tobytes()).decode("ascii")

            vision_ok = client.post(
                "/api/vision/analyze",
                json={
                    "image_base64": f"data:image/jpeg;base64,{b64_leaf}",
                    "query": "My leaf looks good, how do I prevent pests?",
                    "language": "English",
                    "include_audio": False,
                },
            )
            self.assertEqual(vision_ok.status_code, 200)
            vdata = vision_ok.json()
            self.assertTrue(vdata["success"])
            self.assertGreater(vdata["leaf_health"]["healthy_green_pct"], 50.0)
            self.assertIn("advice_translated", vdata)
            self.assertEqual(vdata["language"], "English")

            # Vision validation: empty payload -> 422, corrupt base64 -> 400
            vision_empty = client.post(
                "/api/vision/analyze",
                json={"image_base64": "", "query": "   ", "include_audio": False},
            )
            self.assertEqual(vision_empty.status_code, 422)

            vision_bad = client.post(
                "/api/vision/analyze",
                json={"image_base64": "not-valid-base64!!!", "query": "", "include_audio": False},
            )
            self.assertEqual(vision_bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
