
import threading
import time
import os

import cv2
import streamlit as st
from ultralytics import YOLO

MODEL_NAME = "yolo11n.pt"
CONFIDENCE_THRESHOLD = 0.5
CONFIRM_TIME = 1.5
RESET_TIME = 2.0
CAMERA_INDEX = 0


class LocalPersonDetector:
    def __init__(self):
        self.lock = threading.Lock()
        self.model = YOLO(MODEL_NAME)
        self.frame = None
        self.running = True
        self.camera = None
        self.camera_ready = False
        self.camera_error = None

        self.detection_start = None
        self.absence_start = None
        self.person_present = False
        self.greeting_event = 0

        self.thread = threading.Thread(
            target=self._camera_loop,
            daemon=True
        )
        self.thread.start()

    def _open_camera(self):
        if os.name == "nt":
            camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
            if camera.isOpened():
                return camera
            camera.release()

        return cv2.VideoCapture(CAMERA_INDEX)

    def _camera_loop(self):
        try:
            self.camera = self._open_camera()

            if not self.camera.isOpened():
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

                        if (
                            class_id == 0
                            and confidence >= CONFIDENCE_THRESHOLD
                        ):
                            person_detected = True
                            x1, y1, x2, y2 = map(
                                int, box.xyxy[0]
                            )

                            cv2.rectangle(
                                frame,
                                (x1, y1),
                                (x2, y2),
                                (0, 255, 0),
                                2
                            )

                            cv2.putText(
                                frame,
                                f"Person {confidence:.2f}",
                                (x1, max(25, y1 - 10)),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7,
                                (0, 255, 0),
                                2
                            )

                now = time.time()

                with self.lock:
                    if person_detected:
                        self.absence_start = None

                        if self.detection_start is None:
                            self.detection_start = now

                        if (
                            now - self.detection_start >= CONFIRM_TIME
                            and not self.person_present
                        ):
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

                    status_color = (
                        (0, 255, 0)
                        if self.person_present
                        else (0, 0, 255)
                    )

                    self.frame = frame.copy()

                cv2.putText(
                    frame,
                    status_text,
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    status_color,
                    2
                )

                with self.lock:
                    self.frame = frame.copy()

                time.sleep(0.08)

        except Exception as e:
            self.camera_error = str(e)

        finally:
            if self.camera is not None:
                self.camera.release()
            with self.lock:
                self.camera_ready = False

    def get_frame(self):
        with self.lock:
            if self.frame is None:
                return None
            return self.frame.copy()

    def get_status(self):
        with self.lock:
            return {
                "person_present": self.person_present,
                "confirming": (
                    self.detection_start is not None
                    and not self.person_present
                ),
                "greeting_event": self.greeting_event,
                "camera_ready": self.camera_ready,
                "camera_error": self.camera_error
            }


@st.cache_resource
def get_detector():
    return LocalPersonDetector()


@st.fragment(run_every=1.0)
def render_person_detector(language, autoplay_audio):
    detector = get_detector()
    frame = detector.get_frame()
    status = detector.get_status()

    # Small camera preview on the right
    left, right = st.columns([5, 1])

    with right:
        if frame is not None:
            st.image(
                frame,
                channels="BGR",
                width=150
            )
        else:
            st.caption("Starting camera...")

        if language == "Kannada":
            waiting_text = "ರೈತರಿಗಾಗಿ ಕಾಯುತ್ತಿದೆ..."
            confirming_text = "ಗುರುತಿಸಲಾಗುತ್ತಿದೆ..."
            present_text = "ರೈತರನ್ನು ಗುರುತಿಸಲಾಗಿದೆ!"
            greeting_file = "welcome_kn_native.mp3"
        else:
            waiting_text = "Waiting for a farmer..."
            confirming_text = "Confirming person..."
            present_text = "Farmer detected!"
            greeting_file = "welcome.mp3"

        if status["person_present"]:
            st.success(present_text)
        elif status["confirming"]:
            st.info(confirming_text)
        elif status["camera_ready"]:
            st.caption(waiting_text)
        else:
            st.warning(
                status["camera_error"] or "Camera unavailable"
            )

    # Play greeting only when a new person is confirmed
    last_event = st.session_state.get(
        "person_greeting_event", 0
    )

    if status["greeting_event"] > last_event:
        st.session_state.person_greeting_event = (
            status["greeting_event"]
        )

        greeting_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            greeting_file
        )

        if os.path.exists(greeting_path):
            if autoplay_audio:
                with open(greeting_path, "rb") as audio_file:
                    st.audio(
                        audio_file.read(),
                        format="audio/mp3",
                        autoplay=True
                    )
        else:
            st.warning(
                f"Greeting file not found: {greeting_file}"
            )