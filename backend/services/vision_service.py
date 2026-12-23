"""Background webcam + YOLO person detection service (Streamlit-free)."""

import os
import threading
import time
from typing import Any, Dict, Optional

import cv2
from ultralytics import YOLO

from backend.config import CAMERA_INDEX, YOLO_MODEL_PATH

CONFIDENCE_THRESHOLD = 0.5
CONFIRM_TIME = 1.5
RESET_TIME = 2.0


class LocalPersonDetector:
    """Runs YOLO11n person detection on the local webcam in a daemon thread."""

    def __init__(self):
        self.lock = threading.Lock()
        self.model = YOLO(str(YOLO_MODEL_PATH))
        self.frame = None
        self.running = True
        self.camera = None
        self.camera_ready = False
        self.camera_error: Optional[str] = None

        self.detection_start: Optional[float] = None
        self.absence_start: Optional[float] = None
        self.person_present = False
        self.greeting_event = 0

        self.thread = threading.Thread(target=self._camera_loop, daemon=True)
        self.thread.start()

    def _open_camera(self):
        if os.name == "nt":
            camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
            if camera.isOpened():
                return camera
            camera.release()
        return cv2.VideoCapture(CAMERA_INDEX)

    def _camera_loop(self) -> None:
        try:
            self.camera = self._open_camera()
            if not self.camera.isOpened():
                with self.lock:
                    self.camera_error = "Could not open camera"
                return

            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            with self.lock:
                self.camera_ready = True

            while self.running:
                ok, frame = self.camera.read()
                if not ok:
                    time.sleep(0.1)
                    continue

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

        except Exception as exc:
            with self.lock:
                self.camera_error = str(exc)
        finally:
            if self.camera is not None:
                self.camera.release()
            with self.lock:
                self.camera_ready = False

    def get_frame_jpeg(self) -> Optional[bytes]:
        """Return the latest annotated camera frame encoded as JPEG bytes."""
        with self.lock:
            if self.frame is None:
                return None
            frame_copy = self.frame.copy()

        ok, buffer = cv2.imencode(".jpg", frame_copy)
        return buffer.tobytes() if ok else None

    def get_status(self) -> Dict[str, Any]:
        """Return thread-safe kiosk detection state."""
        with self.lock:
            return {
                "person_present": self.person_present,
                "confirming": self.detection_start is not None and not self.person_present,
                "greeting_event": self.greeting_event,
                "camera_ready": self.camera_ready,
                "camera_error": self.camera_error,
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
