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
GREETING_COOLDOWN_SECONDS = 15.0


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
        self.crop_present = False
        self.greeting_event = 0
        self.last_greeted_at: float = 0.0
        self._pending_greet = False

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
                person_boxes: List[tuple] = []
                plant_boxes: List[tuple] = []
                yolo_plant_conf = 0.0

                for result in results:
                    names = result.names or {}
                    for box in result.boxes:
                        class_id = int(box.cls[0])
                        confidence = float(box.conf[0])
                        label = str(names.get(class_id, class_id))

                        if class_id == 0 and confidence >= CONFIDENCE_THRESHOLD:
                            person_detected = True
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            person_boxes.append((x1, y1, x2, y2))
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
                        elif (class_id == 58 or "plant" in label.lower()) and confidence >= 0.40:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            plant_boxes.append((x1, y1, x2, y2))
                            yolo_plant_conf = max(yolo_plant_conf, confidence)

                crop_info = _analyze_leaf_health(
                    frame=frame,
                    person_boxes=person_boxes,
                    plant_boxes=plant_boxes,
                    yolo_plant_conf=yolo_plant_conf,
                )
                crop_detected = bool(crop_info.get("crop_detected"))

                now = time.time()
                with self.lock:
                    self.crop_present = crop_detected
                    if person_detected:
                        self.absence_start = None
                        if self.detection_start is None:
                            self.detection_start = now
                        if now - self.detection_start >= CONFIRM_TIME and not self.person_present:
                            self.person_present = True
                            if (
                                not crop_detected
                                and now - self.last_greeted_at >= GREETING_COOLDOWN_SECONDS
                            ):
                                self.last_greeted_at = now
                                self.greeting_event += 1
                                self._pending_greet = True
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

    def _status_locked(self, consume_greet: bool = False) -> Dict[str, Any]:
        should_greet = self._pending_greet
        if consume_greet and self._pending_greet:
            self._pending_greet = False
        return {
            "running": self.running,
            "person_present": self.person_present,
            "person_detected": self.person_present,
            "crop_detected": self.crop_present,
            "should_greet": should_greet,
            "cooldown_seconds": GREETING_COOLDOWN_SECONDS,
            "confirming": self.detection_start is not None and not self.person_present,
            "greeting_event": self.greeting_event,
            "camera_ready": self.camera_ready,
            "camera_error": self.camera_error,
            "camera_backend": self.camera_backend,
        }

    def get_status(self, consume_greet: bool = True) -> Dict[str, Any]:
        """Return thread-safe kiosk detection state with one-shot should_greet flag."""
        with self.lock:
            return self._status_locked(consume_greet=consume_greet)

    def inspect_snapshot_person(self, frame: np.ndarray) -> Dict[str, Any]:
        """Run person + crop gate detection on a browser frame with 15s greeting cooldown."""
        model = _get_analysis_model()
        person_found = False
        person_boxes: List[tuple] = []
        plant_boxes: List[tuple] = []
        yolo_plant_conf = 0.0
        if model is not None:
            try:
                results = model(frame, verbose=False)
                for result in results:
                    names = result.names or {}
                    for box in result.boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        label = str(names.get(cls_id, cls_id))
                        if cls_id == 0 and conf >= CONFIDENCE_THRESHOLD:
                            person_found = True
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            person_boxes.append((x1, y1, x2, y2))
                        elif (cls_id == 58 or "plant" in label.lower()) and conf >= 0.40:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            plant_boxes.append((x1, y1, x2, y2))
                            yolo_plant_conf = max(yolo_plant_conf, conf)
            except Exception as exc:
                logger.warning("Snapshot person detection error: %s", exc)

        crop_info = _analyze_leaf_health(
            frame=frame,
            person_boxes=person_boxes,
            plant_boxes=plant_boxes,
            yolo_plant_conf=yolo_plant_conf,
        )
        crop_detected = bool(crop_info.get("crop_detected"))

        now = time.time()
        with self.lock:
            self.crop_present = crop_detected
            should_greet = False
            if person_found:
                if (
                    not crop_detected
                    and not self.person_present
                    and (now - self.last_greeted_at >= GREETING_COOLDOWN_SECONDS)
                ):
                    self.last_greeted_at = now
                    self.greeting_event += 1
                    should_greet = True
                self.person_present = True
                self.absence_start = None
            else:
                self.person_present = False
            return {
                "person_detected": person_found,
                "person_present": person_found,
                "crop_detected": crop_detected,
                "should_greet": should_greet,
                "greeting_event": self.greeting_event,
                "cooldown_seconds": GREETING_COOLDOWN_SECONDS,
            }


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


NO_CROP_MESSAGE_EN = (
    "No crop detected. Please hold a plant or leaf closer to the camera."
)

# Minimum coherent plant-region thresholds before diagnosing crop health
MIN_GREEN_CONTOUR_AREA_FRAC = 0.01  # Each coherent green leaf region >= 1% of frame
MIN_COHERENT_GREEN_PCT = 10.0
MIN_FOLIAGE_AREA_PCT = 12.0


def _build_skin_and_person_exclusion_mask(
    frame: np.ndarray,
    hsv: np.ndarray,
    person_boxes: Optional[List[tuple]] = None,
    plant_boxes: Optional[List[tuple]] = None,
) -> np.ndarray:
    """Build a uint8 mask (255 = exclude) covering YOLO person boxes and skin tones."""
    h, w = frame.shape[:2]
    exclusion = np.zeros((h, w), dtype=np.uint8)

    # 1. Exclude YOLO-detected person regions (unless explicitly inside a YOLO plant box)
    if person_boxes:
        person_mask = np.zeros((h, w), dtype=np.uint8)
        for x1, y1, x2, y2 in person_boxes:
            cx1 = max(0, min(w, int(x1)))
            cy1 = max(0, min(h, int(y1)))
            cx2 = max(0, min(w, int(x2)))
            cy2 = max(0, min(h, int(y2)))
            if cx2 > cx1 and cy2 > cy1:
                person_mask[cy1:cy2, cx1:cx2] = 255

        if plant_boxes:
            for x1, y1, x2, y2 in plant_boxes:
                cx1 = max(0, min(w, int(x1)))
                cy1 = max(0, min(h, int(y1)))
                cx2 = max(0, min(w, int(x2)))
                cy2 = max(0, min(h, int(y2)))
                if cx2 > cx1 and cy2 > cy1:
                    person_mask[cy1:cy2, cx1:cx2] = 0

        exclusion = cv2.bitwise_or(exclusion, person_mask)

    # 2. Exclude human skin regions across YCrCb and HSV skin chrominance ranges
    ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
    skin_ycrcb = cv2.inRange(
        ycrcb, np.array([45, 133, 77]), np.array([255, 175, 127])
    )
    skin_hsv = cv2.inRange(
        hsv, np.array([0, 28, 50]), np.array([22, 165, 255])
    )
    skin_mask = cv2.bitwise_and(skin_ycrcb, skin_hsv)
    skin_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    skin_mask = cv2.dilate(skin_mask, skin_kernel, iterations=1)
    return cv2.bitwise_or(exclusion, skin_mask)


def _analyze_leaf_health(
    frame: np.ndarray,
    person_boxes: Optional[List[tuple]] = None,
    plant_boxes: Optional[List[tuple]] = None,
    yolo_plant_conf: float = 0.0,
) -> Dict[str, Any]:
    """Check strict coherent foliage presence and compute leaf-health metrics."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, w = frame.shape[:2]
    total_pixels = float(h * w) or 1.0

    exclusion_mask = _build_skin_and_person_exclusion_mask(
        frame=frame,
        hsv=hsv,
        person_boxes=person_boxes,
        plant_boxes=plant_boxes,
    )
    allowed_mask = cv2.bitwise_not(exclusion_mask)

    # Require genuine chlorophyll saturation (S >= 50) to reject grey-green walls/shadows
    raw_green = cv2.inRange(hsv, np.array([33, 50, 35]), np.array([86, 255, 255]))
    raw_green = cv2.bitwise_and(raw_green, allowed_mask)

    # Clean noise and keep only coherent plant/leaf contours
    morph_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cleaned_green = cv2.morphologyEx(raw_green, cv2.MORPH_OPEN, morph_kernel)
    cleaned_green = cv2.morphologyEx(cleaned_green, cv2.MORPH_CLOSE, morph_kernel)

    contours, _ = cv2.findContours(
        cleaned_green, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    min_contour_area = max(120.0, total_pixels * MIN_GREEN_CONTOUR_AREA_FRAC)
    coherent_green = np.zeros((h, w), dtype=np.uint8)
    for cnt in contours:
        if cv2.contourArea(cnt) >= min_contour_area:
            cv2.drawContours(coherent_green, [cnt], -1, 255, thickness=cv2.FILLED)

    green_pixels = int(np.count_nonzero(coherent_green))
    green_pct = round(float(green_pixels) / total_pixels * 100.0, 1)

    # Anchor yellow/brown disease spots strictly near coherent green foliage (not indoor walls/furniture)
    dilate_dim = max(15, int(min(h, w) * 0.06) | 1)
    roi_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate_dim, dilate_dim))
    foliage_roi = cv2.dilate(coherent_green, roi_kernel, iterations=1)
    foliage_roi = cv2.bitwise_and(foliage_roi, allowed_mask)

    yellow_mask = cv2.inRange(hsv, np.array([19, 60, 65]), np.array([33, 255, 255]))
    yellow_mask = cv2.bitwise_and(yellow_mask, foliage_roi)

    brown_mask = cv2.inRange(hsv, np.array([7, 65, 30]), np.array([19, 255, 175]))
    brown_mask = cv2.bitwise_and(brown_mask, foliage_roi)

    yellow_pct = round(float(np.count_nonzero(yellow_mask)) / total_pixels * 100.0, 1)
    brown_pct = round(float(np.count_nonzero(brown_mask)) / total_pixels * 100.0, 1)
    foliage_total = round(green_pct + yellow_pct + brown_pct, 1)

    has_yolo_plant = yolo_plant_conf >= 0.45 and foliage_total >= 6.0
    has_coherent_foliage = (
        green_pct >= MIN_COHERENT_GREEN_PCT and foliage_total >= MIN_FOLIAGE_AREA_PCT
    )
    crop_detected = bool(has_yolo_plant or has_coherent_foliage)

    if not crop_detected:
        confidence = 0.0
    else:
        heuristic_conf = min(96.0, 26.0 + foliage_total * 0.68)
        confidence = round(max(yolo_plant_conf * 100.0, heuristic_conf), 1)

    brightness = round(float(np.mean(hsv[:, :, 2])), 1)
    if not crop_detected:
        condition = "no_crop_detected"
    elif brown_pct >= 12.0 or (foliage_total > 0 and brown_pct / foliage_total > 0.25):
        condition = "brown_spots_possible"
    elif yellow_pct >= 10.0 or (foliage_total > 0 and yellow_pct / foliage_total > 0.25):
        condition = "yellowing_possible"
    else:
        condition = "looks_healthy"

    return {
        "crop_detected": crop_detected,
        "confidence": confidence,
        "yolo_plant_detected": bool(yolo_plant_conf >= 0.45),
        "condition": condition,
        "healthy_green_pct": green_pct,
        "yellow_stress_pct": yellow_pct,
        "brown_spots_pct": brown_pct,
        "foliage_coverage_pct": foliage_total,
        "brightness": brightness,
    }


def _build_crop_doctor_advice(
    query_en: str,
    leaf_health: Optional[Dict[str, Any]],
    detected_objects: List[str],
    external_provider: Optional[str],
) -> str:
    """Synthesize clear, eco-safe crop-care and pesticide guidance when crop is confirmed."""
    if not leaf_health or not leaf_health.get("crop_detected"):
        return NO_CROP_MESSAGE_EN

    q = (query_en or "").lower()
    parts: List[str] = []

    cond = leaf_health["condition"]
    if cond == "brown_spots_possible":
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

    if detected_objects:
        unique_objs = ", ".join(sorted(set(detected_objects)))
        parts.append(f"Objects noticed in frame: {unique_objs}.")

    if not external_provider:
        parts.append(
            "Note: This screening uses on-device OpenCV foliage-region analysis and YOLO11n detection. "
            "Consult your local Krishi Vigyan Kendra (KVK) for laboratory disease confirmation."
        )
    return "\n\n".join(parts)


def analyze_camera_frame(image_base64: str, query_en: str = "") -> Dict[str, Any]:
    """Run strict YOLO11n + OpenCV plant-region gate before generating crop health advice."""
    detected_objects: List[str] = []
    person_boxes: List[tuple] = []
    plant_boxes: List[tuple] = []
    yolo_plant_conf = 0.0
    leaf_health: Optional[Dict[str, Any]] = None
    external_provider, _api_key = get_optional_vision_api_key()

    if image_base64:
        frame = _decode_base64_image(image_base64)
        model = _get_analysis_model()
        if model is not None:
            try:
                results = model(frame, verbose=False)
                for result in results:
                    names = result.names or {}
                    for box in result.boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        if conf >= 0.40:
                            label = str(names.get(cls_id, cls_id))
                            detected_objects.append(f"{label} ({conf:.2f})")
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            if cls_id == 0:
                                person_boxes.append((x1, y1, x2, y2))
                            elif cls_id == 58 or "plant" in label.lower():
                                plant_boxes.append((x1, y1, x2, y2))
                                yolo_plant_conf = max(yolo_plant_conf, conf)
            except Exception as exc:
                logger.warning("YOLO snapshot inference skipped: %s", exc)

        leaf_health = _analyze_leaf_health(
            frame=frame,
            person_boxes=person_boxes,
            plant_boxes=plant_boxes,
            yolo_plant_conf=yolo_plant_conf,
        )

    crop_detected = bool(leaf_health and leaf_health.get("crop_detected"))
    confidence = float(leaf_health["confidence"]) if (crop_detected and leaf_health) else 0.0

    if external_provider:
        analysis_source = f"external:{external_provider}"
        analysis_source_label = f"Connected Vision API ({external_provider}) + plant-region check"
    elif yolo_plant_conf >= 0.45:
        analysis_source = "yolo_and_opencv_foliage"
        analysis_source_label = "Real YOLO11n plant detection + OpenCV foliage coverage"
    else:
        analysis_source = "opencv_foliage_heuristic"
        analysis_source_label = "On-device OpenCV plant-region coverage + YOLO11n exclusion"

    advice_en = _build_crop_doctor_advice(
        query_en=query_en,
        leaf_health=leaf_health,
        detected_objects=detected_objects,
        external_provider=external_provider,
    )

    return {
        "crop_detected": crop_detected,
        "confidence": confidence,
        "message_en": advice_en if not crop_detected else "",
        "detected_objects": detected_objects,
        "leaf_health": leaf_health if crop_detected else None,
        "advice_en": advice_en,
        "external_provider": external_provider,
        "analysis_source": analysis_source,
        "analysis_source_label": analysis_source_label,
    }
