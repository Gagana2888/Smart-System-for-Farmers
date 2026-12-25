"""Background webcam + YOLO person detection service (Streamlit-free)."""

import base64
import logging
import os
import threading
import time
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from backend.config import (
    CAMERA_INDEX,
    VISION_MAX_IMAGE_BYTES,
    YOLO_MODEL_PATH,
    get_optional_vision_api_key,
)

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.5
CONFIRM_TIME = 1.5
RESET_TIME = 2.0


class LocalPersonDetector:
    """Runs YOLO11n person detection on the local webcam in a controllable thread."""

    def __init__(self):
        self.lock = threading.Lock()
        self.model = None
        self.frame = None
        self.running = False
        self.camera = None
        self.camera_ready = False
        self.camera_error: Optional[str] = None
        self.camera_backend: Optional[str] = None
        self.thread: Optional[threading.Thread] = None

        self.detection_start: Optional[float] = None
        self.absence_start: Optional[float] = None
        self.person_present = False
        self.greeting_event = 0

    def _open_camera(self):
        """Try default camera backend and fall back to CAP_DSHOW / CAP_MSMF on Windows."""
        attempts = []
        if os.name == "nt":
            attempts.extend(
                [
                    ("CAP_DSHOW", CAMERA_INDEX, cv2.CAP_DSHOW),
                    ("CAP_MSMF", CAMERA_INDEX, cv2.CAP_MSMF),
                    ("DEFAULT", CAMERA_INDEX, None),
                ]
            )
            if CAMERA_INDEX == 0:
                attempts.append(("CAP_DSHOW(1)", 1, cv2.CAP_DSHOW))
        else:
            attempts.append(("DEFAULT", CAMERA_INDEX, None))

        for label, index, backend in attempts:
            camera = None
            try:
                camera = (
                    cv2.VideoCapture(index)
                    if backend is None
                    else cv2.VideoCapture(index, backend)
                )
                if camera is not None and camera.isOpened():
                    ok, _ = camera.read()
                    if ok:
                        with self.lock:
                            self.camera_backend = label
                        return camera
                if camera is not None:
                    camera.release()
            except Exception as exc:
                logger.warning("Camera attempt %s failed: %s", label, exc)
                if camera is not None:
                    try:
                        camera.release()
                    except Exception:
                        pass
        return None

    def _load_model(self) -> Optional[Any]:
        """Lazy-load YOLO inside the worker thread so HTTP endpoints never block."""
        if not YOLO_MODEL_PATH.exists():
            with self.lock:
                self.camera_error = (
                    f"YOLO model file not found at {YOLO_MODEL_PATH.name}. "
                    "Place yolo11n.pt inside ml/models/."
                )
            return None

        try:
            from ultralytics import YOLO
        except ImportError:
            with self.lock:
                self.camera_error = (
                    "ultralytics is not installed. Run: py -m pip install ultralytics"
                )
            logger.warning("ultralytics is not installed; kiosk person detection disabled.")
            return None

        return YOLO(str(YOLO_MODEL_PATH))

    def start(self) -> Dict[str, Any]:
        """Start the detection thread if not already running."""
        with self.lock:
            if self.running and self.thread is not None and self.thread.is_alive():
                return self._status_locked()
            self.running = True
            self.camera_error = None
            self.camera_ready = False
            self.detection_start = None
            self.absence_start = None
            self.person_present = False
            self.thread = threading.Thread(target=self._camera_loop, daemon=True)
            self.thread.start()
            return self._status_locked()

    def _camera_loop(self) -> None:
        try:
            if self.model is None:
                self.model = self._load_model()
            if self.model is None or not self.running:
                return

            self.camera = self._open_camera()
            if self.camera is None or not self.camera.isOpened():
                with self.lock:
                    self.camera_error = (
                        "Could not open webcam. Ensure a camera is connected, not used by "
                        "another app (Zoom/Teams/Browser), and camera permissions are enabled."
                    )
                return

            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            with self.lock:
                self.camera_ready = True
                self.camera_error = None

            failed_reads = 0
            while self.running:
                ok, frame = self.camera.read()
                if not ok:
                    failed_reads += 1
                    if failed_reads >= 20:
                        with self.lock:
                            self.camera_error = (
                                "Camera stream stopped responding. Check webcam connection and restart."
                            )
                        break
                    time.sleep(0.1)
                    continue
                failed_reads = 0

                results = self.model(frame, verbose=False)
                person_detected = False

                for result in results:
                    for box in result.boxes:
                        class_id = int(box.cls[0])
                        confidence = float(box.conf[0])

                        if class_id == 0 and confidence >= CONFIDENCE_THRESHOLD:
                            person_detected = True
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                            cv2.putText(
                                frame,
                                f"Person {confidence:.2f}",
                                (x1, max(25, y1 - 10)),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7,
                                (0, 255, 0),
                                2,
                            )

                now = time.time()
                with self.lock:
                    if person_detected:
                        self.absence_start = None
                        if self.detection_start is None:
                            self.detection_start = now
                        if now - self.detection_start >= CONFIRM_TIME and not self.person_present:
                            self.person_present = True
                            self.greeting_event += 1
                    else:
                        self.detection_start = None
                        if self.person_present:
                            if self.absence_start is None:
                                self.absence_start = now
                            if now - self.absence_start >= RESET_TIME:
                                self.person_present = False
                                self.absence_start = None

                    if self.person_present:
                        status_text = "PERSON PRESENT"
                    elif person_detected:
                        status_text = "CONFIRMING PERSON..."
                    else:
                        status_text = "WAITING FOR PERSON..."

                    status_color = (0, 255, 0) if self.person_present else (0, 0, 255)

                cv2.putText(
                    frame,
                    status_text,
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    status_color,
                    2,
                )

                with self.lock:
                    self.frame = frame.copy()

                time.sleep(0.05)

        except Exception as exc:
            logger.warning("Kiosk camera loop stopped with error: %s", exc)
            with self.lock:
                self.camera_error = str(exc)
        finally:
            if self.camera is not None:
                try:
                    self.camera.release()
                except Exception:
                    pass
                self.camera = None
            with self.lock:
                self.running = False
                self.camera_ready = False

    def stop(self, timeout: float = 2.0) -> Dict[str, Any]:
        """Stop the detection thread and release the webcam cleanly."""
        with self.lock:
            self.running = False
            thread = self.thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)
        with self.lock:
            self.frame = None
            self.camera_ready = False
            self.detection_start = None
            self.absence_start = None
            self.person_present = False
            return self._status_locked()

    def get_frame_jpeg(self) -> Optional[bytes]:
        """Return the latest annotated camera frame encoded as JPEG bytes."""
        with self.lock:
            if self.frame is None:
                return None
            frame_copy = self.frame.copy()

        ok, buffer = cv2.imencode(".jpg", frame_copy)
        return buffer.tobytes() if ok else None

    def _status_locked(self) -> Dict[str, Any]:
        return {
            "running": self.running,
            "person_present": self.person_present,
            "confirming": self.detection_start is not None and not self.person_present,
            "greeting_event": self.greeting_event,
            "camera_ready": self.camera_ready,
            "camera_error": self.camera_error,
            "camera_backend": self.camera_backend,
        }

    def get_status(self) -> Dict[str, Any]:
        """Return thread-safe kiosk detection state."""
        with self.lock:
            return self._status_locked()


_detector_instance: Optional[LocalPersonDetector] = None
_detector_lock = threading.Lock()


def get_detector() -> LocalPersonDetector:
    """Lazy-initialize and return the shared LocalPersonDetector singleton."""
    global _detector_instance
    with _detector_lock:
        if _detector_instance is None:
            _detector_instance = LocalPersonDetector()
    return _detector_instance


def shutdown_detector() -> None:
    """Stop and clear the shared detector singleton if running."""
    global _detector_instance
    with _detector_lock:
        detector = _detector_instance
        _detector_instance = None
    if detector is not None:
        detector.stop()


_shared_analysis_model = None
_analysis_model_lock = threading.Lock()


def _get_analysis_model():
    """Lazy-load YOLO11n once for snapshot object inspection without locking the webcam."""
    global _shared_analysis_model
    with _analysis_model_lock:
        if _shared_analysis_model is not None:
            return _shared_analysis_model
        if not YOLO_MODEL_PATH.exists():
            return None
        try:
            from ultralytics import YOLO
            _shared_analysis_model = YOLO(str(YOLO_MODEL_PATH))
            return _shared_analysis_model
        except Exception as exc:
            logger.warning("YOLO analysis model unavailable: %s", exc)
            return None


def _decode_base64_image(image_base64: str) -> np.ndarray:
    """Decode a base64 (or data URI) image safely with a strict 5 MB byte cap."""
    raw_b64 = image_base64.strip()
    if "," in raw_b64 and raw_b64.lower().startswith("data:image"):
        raw_b64 = raw_b64.split(",", 1)[1].strip()

    try:
        image_bytes = base64.b64decode(raw_b64, validate=True)
    except Exception as exc:
        raise ValueError("Invalid base64 image payload.") from exc

    if len(image_bytes) == 0:
        raise ValueError("Decoded image payload is empty.")
    if len(image_bytes) > VISION_MAX_IMAGE_BYTES:
        raise OverflowError(
            f"Image exceeds maximum allowed size of {VISION_MAX_IMAGE_BYTES // (1024 * 1024)} MB."
        )

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("Could not decode image bytes. Use a valid JPEG or PNG snapshot.")
    return frame


def _analyze_leaf_health(frame: np.ndarray) -> Dict[str, Any]:
    """Compute lightweight HSV color-health heuristics for visible crop/leaf foliage."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    total_pixels = float(frame.shape[0] * frame.shape[1]) or 1.0

    # Healthy green foliage
    green_mask = cv2.inRange(hsv, np.array([32, 40, 35]), np.array([88, 255, 255]))
    # Yellowing / chlorosis / early nutrient deficiency
    yellow_mask = cv2.inRange(hsv, np.array([18, 45, 55]), np.array([32, 255, 255]))
    # Brown / dry / blight-like spots
    brown_mask = cv2.inRange(hsv, np.array([5, 50, 25]), np.array([18, 255, 190]))

    green_pct = round(float(np.count_nonzero(green_mask)) / total_pixels * 100.0, 1)
    yellow_pct = round(float(np.count_nonzero(yellow_mask)) / total_pixels * 100.0, 1)
    brown_pct = round(float(np.count_nonzero(brown_mask)) / total_pixels * 100.0, 1)
    foliage_total = green_pct + yellow_pct + brown_pct

    brightness = round(float(np.mean(hsv[:, :, 2])), 1)
    if foliage_total < 8.0:
        condition = "low_foliage_visible"
    elif brown_pct >= 12.0 or (foliage_total > 0 and brown_pct / foliage_total > 0.25):
        condition = "brown_spots_possible"
    elif yellow_pct >= 10.0 or (foliage_total > 0 and yellow_pct / foliage_total > 0.25):
        condition = "yellowing_possible"
    else:
        condition = "looks_healthy"

    return {
        "condition": condition,
        "healthy_green_pct": green_pct,
        "yellow_stress_pct": yellow_pct,
        "brown_spots_pct": brown_pct,
        "foliage_coverage_pct": round(foliage_total, 1),
        "brightness": brightness,
    }


def _build_crop_doctor_advice(
    query_en: str,
    leaf_health: Optional[Dict[str, Any]],
    detected_objects: List[str],
    external_provider: Optional[str],
) -> str:
    """Synthesize clear, eco-safe crop-care and pesticide guidance."""
    q = (query_en or "").lower()
    parts: List[str] = []

    if leaf_health:
        cond = leaf_health["condition"]
        if cond == "low_foliage_visible":
            parts.append(
                "Limited green foliage was visible in the frame. Hold the affected leaf closer "
                "in bright daylight against a plain background for a clearer scan."
            )
        elif cond == "brown_spots_possible":
            parts.append(
                f"Detected {leaf_health['brown_spots_pct']}% brownish/dry tones relative to visible foliage, "
                "which may indicate fungal leaf spot, early blight, or moisture stress."
            )
            parts.append(
                "Eco-safe action: Prune and remove severely spotted leaves, avoid overhead evening watering "
                "to reduce fungal spread, and consider a preventive neem oil spray (3–5 ml/L with mild soap) "
                "or copper-based / Trichoderma bio-fungicide following label safety directions."
            )
        elif cond == "yellowing_possible":
            parts.append(
                f"Detected {leaf_health['yellow_stress_pct']}% yellowish tones, often linked to nitrogen or "
                "iron deficiency, root waterlogging, or sap-sucking pests (like aphids or whiteflies)."
            )
            parts.append(
                "Eco-safe action: Check soil drainage first, inspect the leaf underside for small insects, "
                "apply balanced organic compost or recommended foliar nutrients, and use neem oil or yellow "
                "sticky traps before reaching for chemical sprays."
            )
        else:
            parts.append(
                f"Visible foliage looks predominantly healthy ({leaf_health['healthy_green_pct']}% green coverage). "
                "Maintain regular irrigation, weed control, and weekly leaf-underside checks."
            )

    if any(w in q for w in ("pest", "insect", "bug", "worm", "aphid", "mite", "whitefly", "spray", "pesticide")):
        parts.append(
            "Pest spray safety: Spray only during calm early morning or late evening hours (never during rain or "
            "harsh midday sun), wear gloves and a mask, rotate bio-pesticides like neem oil (azadirachtin) or "
            "Bacillus thuringiensis (Bt) to avoid resistance, and follow pre-harvest waiting periods."
        )
    elif any(w in q for w in ("fungus", "fungal", "blight", "rust", "mildew", "rot", "spot")):
        parts.append(
            "Fungal care: Improve spacing for airflow, avoid waterlogging around roots, and test bio-controls "
            "such as Trichoderma viride or Pseudomonas fluorescens before synthetic fungicides."
        )
    elif any(w in q for w in ("fertilizer", "nutrient", "nitrogen", "urea", "yellow", "growth")):
        parts.append(
            "Nutrient tip: Confirm exact NPK dosages with a certified Soil Health Card test rather than "
            "over-applying urea, which attracts sap-sucking pests."
        )
    elif not leaf_health:
        parts.append(
            "For accurate crop diagnosis, point your camera clearly at an affected leaf or stem and describe "
            "any spots, yellowing, curling, or insects you notice."
        )

    if detected_objects:
        unique_objs = ", ".join(sorted(set(detected_objects)))
        parts.append(f"Objects noticed in frame: {unique_objs}.")

    if not external_provider:
        parts.append(
            "Note: This screening uses on-device OpenCV foliage heuristics and YOLO11n detection. "
            "Consult your local Krishi Vigyan Kendra (KVK) for laboratory disease confirmation."
        )
    return "\n\n".join(parts)


def analyze_camera_frame(image_base64: str, query_en: str = "") -> Dict[str, Any]:
    """Inspect a camera snapshot (YOLO11n + OpenCV leaf heuristics) and formulate eco-safe advice."""
    detected_objects: List[str] = []
    leaf_health: Optional[Dict[str, Any]] = None
    external_provider, _api_key = get_optional_vision_api_key()

    if image_base64:
        frame = _decode_base64_image(image_base64)
        leaf_health = _analyze_leaf_health(frame)

        model = _get_analysis_model()
        if model is not None:
            try:
                results = model(frame, verbose=False)
                for result in results:
                    names = result.names or {}
                    for box in result.boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        if conf >= 0.45:
                            label = str(names.get(cls_id, cls_id))
                            detected_objects.append(f"{label} ({conf:.2f})")
            except Exception as exc:
                logger.warning("YOLO snapshot inference skipped: %s", exc)

    advice_en = _build_crop_doctor_advice(
        query_en=query_en,
        leaf_health=leaf_health,
        detected_objects=detected_objects,
        external_provider=external_provider,
    )

    return {
        "detected_objects": detected_objects,
        "leaf_health": leaf_health,
        "advice_en": advice_en,
        "external_provider": external_provider,
    }
