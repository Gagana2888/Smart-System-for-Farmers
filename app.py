import streamlit as st
from query_router import detect_intent
from weather_module import get_weather
from crop_module import recommend_crop, recommend_crop_advisory, SOIL_NAMES_KN
from utils import extract_city
from scheme_module import get_scheme_info, get_all_schemes, format_scheme, get_live_portal_url, get_live_portal_note
from gtts import gTTS
from deep_translator import GoogleTranslator
import base64
import hashlib
import io
import os
import speech_recognition as sr
import streamlit.components.v1 as components


# ==============================
# CROP TRANSLATIONS
# ==============================
CROP_TEXT = {
    "English": {
        "title": "🌾 Crop Recommendation Advisory",
        "city": "📍 Enter City Name",
        "soil": "🌱 Select Soil Type",
        "nutrient": "🧪 Soil Nutrient Information",
        "nitrogen": "Nitrogen (N)",
        "phosphorus": "Phosphorus (P)",
        "potassium": "Potassium (K)",
        "ph": "Soil pH",
        "recommend": "🌾 Recommend Crop",
        "back": "⬅ Back to Menu",
        "analyzing": "Analyzing soil structure and local climate...",
        "weather_error": "❌ Please provide a city name to look up weather information.",
    },

    "ಕನ್ನಡ": {
        "title": "🌾 ಬೆಳೆ ಶಿಫಾರಸು ಸಲಹೆ",
        "city": "📍 ನಗರದ ಹೆಸರನ್ನು ನಮೂದಿಸಿ",
        "soil": "🌱 ಮಣ್ಣಿನ ವಿಧವನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "nutrient": "🧪 ಮಣ್ಣಿನ ಪೋಷಕಾಂಶಗಳ ಮಾಹಿತಿ",
        "nitrogen": "ಸಾರಜನಕ (N)",
        "phosphorus": "ರಂಜಕ (P)",
        "potassium": "ಪೊಟ್ಯಾಸಿಯಮ್ (K)",
        "ph": "ಮಣ್ಣಿನ pH",
        "recommend": "🌾 ಬೆಳೆ ಶಿಫಾರಸು ಮಾಡಿ",
        "back": "⬅ ಮುಖ್ಯ ಮೆನುಗೆ ಹಿಂತಿರುಗಿ",
        "analyzing": "ಮಣ್ಣಿನ ಗುಣಲಕ್ಷಣ ಮತ್ತು ಸ್ಥಳೀಯ ಹವಾಮಾನವನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...",
        "weather_error": "❌ ಹವಾಮಾನ ಮಾಹಿತಿಗಾಗಿ ನಗರದ ಹೆಸರನ್ನು ನಮೂದಿಸಿ.",
    }
}



# ==============================
# PAGE CONFIG
# ==============================
st.set_page_config(
    page_title="Smart System for Farmers",
    page_icon="🌾",
    layout="wide"
)

# ==============================
# MODERN AGRICULTURE PORTAL UI
# ==============================

st.markdown("""
<style>

html, body, [class*="css"] {
    font-family: 'Segoe UI', sans-serif;
}

/* Main background */
.stApp {
    background: #f7faf7;
    color: #1b3a28;
}

.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp [data-testid="stHeading"] * {
    color: #1b3a28 !important;
}

.stApp [data-testid="stWidgetLabel"] label,
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stWidgetLabel"] span,
.stApp [data-testid="stAudioInput"] label,
.stApp [data-testid="stAudioInput"] p,
.stApp [data-testid="stSelectbox"] label,
.stApp [data-testid="stTextInput"] label,
.stApp [data-testid="stNumberInput"] label {
    color: #1b3a28 !important;
    font-weight: 600;
}

.voice-heading {
    color: #1b3a28;
    font-size: 20px;
    font-weight: 700;
    margin: 6px 0 12px 0;
}

.block-container {
    max-width: 1200px;
    padding-top: 1rem;
    padding-bottom: 2rem;
}

/* Hide Streamlit decoration */
#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

header {
    visibility: hidden;
}

/* ==============================
   HEADER
   ============================== */

.portal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 4px 18px 4px;
}

.brand {
    font-size: 25px;
    font-weight: 700;
    color: #1f5c3a;
    white-space: nowrap;
}

.brand span {
    font-size: 24px;
}

/* ==============================
   HERO
   ============================== */

.hero {
    min-height: 310px;
    border-radius: 22px;
    overflow: hidden;

    background:
        linear-gradient(
            90deg,
            rgba(20, 62, 39, 0.94) 0%,
            rgba(20, 62, 39, 0.82) 42%,
            rgba(20, 62, 39, 0.20) 100%
        ),
        url("https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1400&q=85");

    background-size: cover;
    background-position: center;

    display: flex;
    align-items: center;
    padding: 40px 55px;
    box-sizing: border-box;
    margin-bottom: 28px;
}

.hero-content {
    max-width: 560px;
    color: white;
}

.hero-label {
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 12px;
    opacity: 0.9;
}

.hero-title {
    font-size: 40px;
    line-height: 1.1;
    font-weight: 700;
    margin-bottom: 14px;
}

.hero-text {
    font-size: 16px;
    line-height: 1.6;
    opacity: 0.92;
    margin-bottom: 22px;
}

/* ==============================
   SECTION TITLE
   ============================== */

.section-title {
    text-align: center;
    color: #244b35;
    font-size: 23px;
    font-weight: 700;
    margin: 8px 0 18px 0;
}

/* ==============================
   SERVICE CARDS
   ============================== */

.service-card {
    background: white;
    border: 1px solid #e2ebe3;
    border-radius: 16px;
    padding: 20px 18px;
    min-height: 135px;

    box-shadow: 0 3px 12px rgba(31, 92, 58, 0.06);

    transition: all 0.2s ease;
}

.service-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 20px rgba(31, 92, 58, 0.12);
}

.card-icon {
    font-size: 25px;
    margin-bottom: 8px;
}

.card-title {
    color: #244b35;
    font-size: 16px;
    font-weight: 700;
    margin-bottom: 6px;
}

.card-text {
    color: #66736a;
    font-size: 13px;
    line-height: 1.45;
}

/* ==============================
   BUTTONS
   ============================== */

.stButton > button {
    background: #2f7048;
    color: white;
    border: none;
    border-radius: 9px;
    min-height: 42px;
    font-size: 15px;
    font-weight: 600;
}

.stButton > button:hover {
    background: #245b39;
    color: white;
    border: none;
}

/* ==============================
   INPUTS
   ============================== */

.stTextInput > div > div > input,
.stSelectbox > div > div {
    border-radius: 9px;
}

/* ==============================
   SERVICE HERO
   ============================== */

.service-hero {
    min-height: 185px;
    border-radius: 20px;
    overflow: hidden;
    display: flex;
    align-items: center;
    padding: 30px 42px;
    margin: 8px 0 24px 0;
    box-sizing: border-box;
    background-size: cover;
    background-position: center;
    position: relative;
}

.service-hero-content {
    color: white;
    max-width: 620px;
    position: relative;
    z-index: 2;
}

.service-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 8px;
    opacity: 0.9;
}

.service-title {
    font-size: 30px;
    line-height: 1.15;
    font-weight: 700;
    margin-bottom: 8px;
}

.service-description {
    font-size: 14px;
    line-height: 1.5;
    opacity: 0.94;
}

/* ==============================
   BACK BUTTON
   ============================== */

.back-button {
    margin-top: 22px;
}

.st-key-global_mic_toggle button {
    background: #f2f9f4 !important;
    color: #1b3a28 !important;
    border: 1px solid #b8d8c0 !important;
    border-radius: 999px !important;
    min-height: 38px !important;
    padding: 4px 14px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

.st-key-global_mic_toggle button:hover {
    background: #e3f2e7 !important;
    color: #1b3a28 !important;
    border-color: #2f7048 !important;
}

.st-key-global_mic_toggle button [data-testid="stIconMaterial"],
.st-key-global_mic_toggle button svg {
    color: #2f7048 !important;
}

</style>
""", unsafe_allow_html=True)


# ==============================
# SESSION STATE
# ==============================

if "page" not in st.session_state:
    st.session_state.page = "home"


def navigate_to(target_page):
    """Switch active page cleanly in a single Streamlit run via button on_click."""
    st.session_state.page = target_page


# ==============================
# GLOBAL LANGUAGE
# ==============================

if "language" not in st.session_state:
    st.session_state.language = "English"

language = st.session_state.language



# ==============================
# AUTO AUDIO FUNCTION
# ==============================
def autoplay_audio(file_path, autoplay=True):
    is_kn = st.session_state.get("language") == "ಕನ್ನಡ"
    try:
        with open(file_path, "rb") as f:
            audio_bytes = f.read()

        if not audio_bytes:
            msg = (
                f"🔊 ರಚಿಸಿದ ಧ್ವನಿ ಫೈಲ್ ಖಾಲಿಯಾಗಿದೆ: {file_path}"
                if is_kn
                else f"🔊 Generated audio file is empty: {file_path}"
            )
            st.error(msg)
            return False

        st.audio(audio_bytes, format="audio/mp3", autoplay=autoplay)
        return True

    except FileNotFoundError:
        msg = (
            f"🔊 ಧ್ವನಿ ಫೈಲ್ ಕಂಡುಬಂದಿಲ್ಲ: {file_path}"
            if is_kn
            else f"🔊 Audio file not found: {file_path}"
        )
        st.error(msg)
        return False
    except Exception as exc:
        msg = (
            f"🔊 ಧ್ವನಿಯನ್ನು ಪ್ಲೇ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ ({file_path}): {exc}"
            if is_kn
            else f"🔊 Could not play audio ({file_path}): {exc}"
        )
        st.error(msg)
        return False


# ==============================
# SERVICE HERO HELPER
# ==============================
def render_service_hero(label, title, description, image_url):
    st.markdown(
        f"""
        <div class=\"service-hero\" style=\"
        background-image:
        linear-gradient(90deg, rgba(24, 70, 43, 0.94), rgba(24, 70, 43, 0.28)),
        url('{image_url}');
        ">
            <div class=\"service-hero-content\">
                <div class=\"service-label\">{label}</div>
                <div class=\"service-title\">{title}</div>
                <div class=\"service-description\">{description}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==============================
# VOICE INPUT & OUTPUT HELPERS
# ==============================
SPEECH_LANG_OPTIONS = {
    "Indian English (en-IN)": "en-IN",
    "ಕನ್ನಡ (kn-IN)": "kn-IN",
}


def transcribe_audio(audio_bytes, speech_lang_code, ui_language="English"):
    """Convert recorded WAV audio bytes to text using SpeechRecognition."""
    if not audio_bytes:
        msg = (
            "ಯಾವುದೇ ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಆಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
            if ui_language == "ಕನ್ನಡ"
            else "No audio recorded. Please try again."
        )
        return None, msg

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
        text = recognizer.recognize_google(audio_data, language=speech_lang_code)
        if not text or not text.strip():
            msg = (
                "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                if ui_language == "ಕನ್ನಡ"
                else "Could not understand the audio. Please speak clearly and retry."
            )
            return None, msg
        return text.strip(), None
    except sr.UnknownValueError:
        msg = (
            "ಧ್ವನಿಯನ್ನು ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾಗಿ ಮಾತನಾಡಿ ಮತ್ತು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
            if ui_language == "ಕನ್ನಡ"
            else "Could not understand the audio clearly. Please speak clearly and retry."
        )
        return None, msg
    except sr.RequestError:
        msg = (
            "ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಇಂಟರ್ನೆಟ್ ಸಂಪಕವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
            if ui_language == "ಕನ್ನಡ"
            else "Speech recognition service is unavailable. Check your internet connection and retry."
        )
        return None, msg
    except Exception as exc:
        msg = (
            f"ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ದೋಷ: {exc}"
            if ui_language == "ಕನ್ನಡ"
            else f"Audio recognition error: {exc}"
        )
        return None, msg


def translate_query_for_routing(text):
    """Translate non-ASCII (e.g., Kannada) text to English for keyword/city routing."""
    if not text:
        return ""
    if all(ord(ch) < 128 for ch in text):
        return text
    has_kannada = any("\u0c80" <= ch <= "\u0cff" for ch in text)
    source_lang = "kn" if has_kannada else "auto"
    try:
        translated = GoogleTranslator(source=source_lang, target="en").translate(text)
        return translated or text
    except Exception:
        return text


def generate_voice_file(text, lang_code, filename="voice_response.mp3"):
    """Generate an MP3 file with gTTS and return (success, error_message)."""
    is_kn = st.session_state.get("language") == "ಕನ್ನಡ"
    if not text or not str(text).strip():
        return False, (
            "ಧ್ವನಿಗೆ ಪರಿವರ್ತಿಸಲು ಯಾವುದೇ ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ."
            if is_kn
            else "No text available to convert to speech."
        )
    try:
        tts = gTTS(text=str(text), lang=lang_code, slow=False)
        tts.save(filename)
        if not os.path.exists(filename) or os.path.getsize(filename) == 0:
            return False, (
                f"ರಚಿಸಿದ ಧ್ವನಿ ಫೈಲ್ ಕಾಣೆಯಾಗಿದೆ ಅಥವಾ ಖಾಲಿಯಾಗಿದೆ: {filename}"
                if is_kn
                else f"Generated audio file is missing or empty: {filename}"
            )
        return True, None
    except Exception as exc:
        return False, (
            f"ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲು ವಿಫಲವಾಗಿದೆ ({lang_code}): {exc}"
            if is_kn
            else f"Voice generation failed ({lang_code}): {exc}"
        )


def speak_text(text, lang_code, filename="voice_response.mp3", autoplay=True):
    """Reuse gTTS and autoplay_audio to generate and play a response aloud."""
    ok, err = generate_voice_file(text, lang_code, filename)
    if not ok:
        st.error(f"🔊 {err}")
        return False
    return autoplay_audio(filename, autoplay=autoplay)


def render_voice_input(page_key, ui_language, target_state_key=None, inline_feedback=True):
    """Render st.audio_input with en-IN / kn-IN selection, recognized text display, and retry."""
    reset_key = f"voice_reset_{page_key}"
    hash_key = f"voice_hash_{page_key}"
    text_key = f"voice_text_{page_key}"
    err_key = f"voice_err_{page_key}"
    lang_key = f"voice_lang_{page_key}"
    prev_ui_lang_key = f"voice_prev_ui_lang_{page_key}"

    if reset_key not in st.session_state:
        st.session_state[reset_key] = 0

    default_speech = (
        "ಕನ್ನಡ (kn-IN)" if ui_language == "ಕನ್ನಡ" else "Indian English (en-IN)"
    )
    if lang_key not in st.session_state or st.session_state.get(prev_ui_lang_key) != ui_language:
        st.session_state[lang_key] = default_speech
        st.session_state[prev_ui_lang_key] = ui_language

    mic_label = (
        "🎙️ ಧ್ವನಿ ಮೂಲಕ ಕೇಳಿ (ಮೈಕ್ರೊಫೋನ್)"
        if ui_language == "ಕನ್ನಡ"
        else "🎙️ Speak Your Query (Microphone)"
    )
    lang_label = "ಭಾಷೆ (ಧ್ವನಿ)" if ui_language == "ಕನ್ನಡ" else "Speech Language"
    retry_label = "🔄 ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ" if ui_language == "ಕನ್ನಡ" else "🔄 Retry"
    recognized_prefix = (
        "🗣️ ಗುರುತಿಸಿದ ಪಠ್ಯ:" if ui_language == "ಕನ್ನಡ" else "🗣️ Recognized Text:"
    )
    processing_msg = (
        "🎙️ ಧ್ವನಿಯನ್ನು ಪಠ್ಯಕ್ಕೆ ಪರಿವರ್ತಿಸಲಾಗುತ್ತಿದೆ..."
        if ui_language == "ಕನ್ನಡ"
        else "🎙️ Converting speech to text..."
    )

    col_mic, col_lang = st.columns([1.4, 1])
    with col_lang:
        selected_speech = st.selectbox(
            lang_label,
            list(SPEECH_LANG_OPTIONS.keys()),
            key=lang_key,
            format_func=lambda opt: (
                "ಇಂಗ್ಲಿಷ್ (en-IN)"
                if (ui_language == "ಕನ್ನಡ" and opt == "Indian English (en-IN)")
                else opt
            ),
        )
    speech_code = SPEECH_LANG_OPTIONS[selected_speech]

    with col_mic:
        audio_value = st.audio_input(
            mic_label,
            key=f"audio_input_{page_key}_{st.session_state[reset_key]}",
            label_visibility="collapsed" if not inline_feedback else "visible",
        )

    if audio_value is not None:
        audio_bytes = audio_value.getvalue()
        audio_digest = hashlib.md5(f"{speech_code}:".encode() + audio_bytes).hexdigest()

        if st.session_state.get(hash_key) != audio_digest:
            with st.spinner(processing_msg):
                recognized, error = transcribe_audio(audio_bytes, speech_code, ui_language)
            st.session_state[hash_key] = audio_digest
            st.session_state[text_key] = recognized
            st.session_state[err_key] = error

            if recognized and target_state_key:
                if target_state_key == "crop_city_input":
                    routed = translate_query_for_routing(recognized)
                    detected = extract_city(routed)
                    st.session_state[target_state_key] = detected or routed.strip()
                else:
                    st.session_state[target_state_key] = recognized

    if inline_feedback:
        if st.session_state.get(err_key):
            st.error(f"❌ {st.session_state[err_key]}")
            if st.button(retry_label, key=f"retry_btn_{page_key}"):
                st.session_state[reset_key] += 1
                st.session_state.pop(hash_key, None)
                st.session_state.pop(text_key, None)
                st.session_state.pop(err_key, None)
                st.rerun()

        recognized_text = st.session_state.get(text_key)
        if recognized_text:
            st.info(f"{recognized_prefix} {recognized_text}")
        return recognized_text

    return st.session_state.get(text_key)


def handle_menu_voice_query(spoken_text, ui_language, page_key="menu"):
    """Route a spoken query through detect_intent, cache the response, and autoplay once."""
    selected_speech = st.session_state.get(f"voice_lang_{page_key}", "Indian English (en-IN)")
    speech_code = SPEECH_LANG_OPTIONS.get(selected_speech, "en-IN")
    effective_lang = "ಕನ್ನಡ" if (ui_language == "ಕನ್ನಡ" or speech_code == "kn-IN") else "English"

    voice_hash = st.session_state.get(f"voice_hash_{page_key}", spoken_text)
    cache_key = f"{voice_hash}:{effective_lang}"
    cache_state_key = f"{page_key}_voice_cache"
    autoplay_state_key = f"{page_key}_voice_autoplay_done"
    cached = st.session_state.get(cache_state_key)

    if not cached or cached.get("key") != cache_key:
        routing_query = translate_query_for_routing(spoken_text)
        intent = detect_intent(routing_query)
        result = {
            "key": cache_key,
            "intent": intent,
            "status": "info",
            "text": "",
            "lang_code": "kn" if effective_lang == "ಕನ್ನಡ" else "en",
            "audio_file": None,
            "audio_error": None,
            "crop_city": None,
        }

        if intent == "weather":
            city = extract_city(routing_query)
            if not city:
                result["status"] = "warning"
                result["text"] = (
                    "❌ ನಗರವನ್ನು ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ನಗರದ ಹೆಸರನ್ನು ಸೇರಿಸಿ (ಉದಾ: ಮೈಸೂರು ಹವಾಮಾನ)."
                    if effective_lang == "ಕನ್ನಡ"
                    else "❌ City not detected. Please include a city name (e.g., 'Weather in Mysore')."
                )
            else:
                response = get_weather(city)
                if not isinstance(response, dict):
                    result["status"] = "error"
                    if effective_lang == "ಕನ್ನಡ":
                        try:
                            result["text"] = GoogleTranslator(source="en", target="kn").translate(str(response))
                        except Exception:
                            result["text"] = "❌ ಹವಾಮಾನ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."
                    else:
                        result["text"] = str(response)
                else:
                    weather_text = (
                        f"Weather in {response['city']}\n\n"
                        f"Temperature: {response['temperature']}°C\n"
                        f"Condition: {response['condition']}\n"
                        f"Humidity: {response['humidity']}%\n"
                        f"Wind Speed: {response['wind_speed']} m/s\n"
                        f"Rainfall: {response['rainfall']} mm"
                    )
                    result["status"] = "success"
                    result["audio_file"] = "weather_report.mp3"
                    if effective_lang == "English":
                        result["text"] = weather_text
                        result["lang_code"] = "en"
                    else:
                        try:
                            result["text"] = GoogleTranslator(source="en", target="kn").translate(weather_text)
                            result["lang_code"] = "kn"
                        except Exception:
                            result["text"] = weather_text
                            result["lang_code"] = "en"

        elif intent == "scheme":
            scheme = get_scheme_info(routing_query)
            if not scheme:
                result["status"] = "warning"
                result["text"] = (
                    "❌ ಹೊಂದುವ ಸರ್ಕಾರಿ ಯೋಜನೆ ಕಂಡುಬಂದಿಲ್ಲ. PM Kisan, Crop Insurance ಅಥವಾ KCC ಪ್ರಯತ್ನಿಸಿ."
                    if effective_lang == "ಕನ್ನಡ"
                    else "❌ No matching scheme found. Try PM Kisan, Crop Insurance, or KCC."
                )
            else:
                result["status"] = "success"
                result["audio_file"] = "scheme_report.mp3"
                if effective_lang == "English":
                    result["text"] = format_scheme(scheme, "English")
                    result["lang_code"] = "en"
                else:
                    result["text"] = format_scheme(scheme, "ಕನ್ನಡ")
                    result["lang_code"] = "kn"

        elif intent == "crop":
            city = extract_city(routing_query)
            result["crop_city"] = city
            if city:
                st.session_state["crop_city_input"] = city
            result["status"] = "info"
            result["audio_file"] = "crop_report.mp3"
            if effective_lang == "ಕನ್ನಡ":
                result["text"] = (
                    "🌱 ಬೆಳೆ ಶಿಫಾರಸು ಮಾಡ್ಯೂಲ್ ಗುರುತಿಸಲಾಗಿದೆ"
                    + (f" (ನಗರ: {city})" if city else "")
                    + ". ಮಣ್ಣಿನ ಪ್ರಕಾರ ಮತ್ತು N, P, K, pH ವಿವರಗಳನ್ನು ನಮೂದಿಸಲು ಬೆಳೆ ಶಿಫಾರಸು ಪುಟವನ್ನು ತೆರೆಯಿರಿ."
                )
                result["lang_code"] = "kn"
            else:
                result["text"] = (
                    "🌱 Crop Recommendation detected"
                    + (f" (City: {city})" if city else "")
                    + ". Open Crop Recommendation to enter your soil type and N, P, K, pH values."
                )
                result["lang_code"] = "en"

        else:
            result["status"] = "info"
            result["audio_file"] = "voice_response.mp3"
            result["text"] = (
                "❓ ದಯವಿಟ್ಟು ಹವಾಮಾನ, ಬೆಳೆ ಶಿಫಾರಸು ಅಥವಾ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ."
                if effective_lang == "ಕನ್ನಡ"
                else "❓ Please ask about weather, crop recommendation, or government schemes."
            )
            result["lang_code"] = "kn" if effective_lang == "ಕನ್ನಡ" else "en"

        if result["audio_file"] and result["text"]:
            ok, err = generate_voice_file(result["text"], result["lang_code"], result["audio_file"])
            if not ok:
                result["audio_file"] = None
                result["audio_error"] = err

        st.session_state[cache_state_key] = result
        cached = result

    status = cached.get("status", "info")
    if status == "success":
        st.success(cached["text"])
    elif status == "warning":
        st.warning(cached["text"])
    elif status == "error":
        st.error(cached["text"])
    else:
        st.info(cached["text"])

    if cached.get("audio_error"):
        st.error(f"🔊 {cached['audio_error']}")
    elif cached.get("audio_file"):
        should_autoplay = st.session_state.get(autoplay_state_key) != cache_key
        st.session_state[autoplay_state_key] = cache_key
        autoplay_audio(cached["audio_file"], autoplay=should_autoplay)

    if cached.get("intent") == "crop":
        btn_label = (
            "🌱 ಬೆಳೆ ಶಿಫಾರಸು ತೆರೆಯಿರಿ →"
            if effective_lang == "ಕನ್ನಡ"
            else "🌱 Open Crop Recommendation →"
        )
        st.button(
            btn_label,
            key=f"{page_key}_voice_go_crop",
            on_click=navigate_to,
            args=("crop",),
        )


def toggle_global_voice():
    """Toggle the compact header voice recording controls."""
    st.session_state["global_voice_open"] = not st.session_state.get("global_voice_open", False)


def render_global_header():
    """Render original single-line header with compact mic trigger beside the language selector."""
    header_left, header_voice, header_right = st.columns([3.5, 1.4, 1.1])

    with header_right:
        st.selectbox(
            "Language",
            ["English", "ಕನ್ನಡ"],
            key="language",
            label_visibility="collapsed",
        )

    current_lang = st.session_state.language

    with header_left:
        brand_title = (
            "🌾 ರೈತರಿಗಾಗಿ ಸ್ಮಾರ್ಟ್ ವ್ಯವಸ್ಥೆ"
            if current_lang == "ಕನ್ನಡ"
            else "🌾 SMART SYSTEM FOR FARMERS"
        )
        st.markdown(
            f"""
            <div class="portal-header">
                <div class="brand">
                    {brand_title}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with header_voice:
        mic_btn_label = "ಮಾತನಾಡಲು ಒತ್ತಿರಿ" if current_lang == "ಕನ್ನಡ" else "Tap to speak"
        mic_help_text = (
            "ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳನ್ನು ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಕೇಳಿ"
            if current_lang == "ಕನ್ನಡ"
            else "Ask your farming questions in English or Kannada"
        )
        st.button(
            mic_btn_label,
            key="global_mic_toggle",
            icon=":material/mic:",
            help=mic_help_text,
            on_click=toggle_global_voice,
            use_container_width=True,
        )

    spoken_global_query = st.session_state.get("voice_text_global")
    if st.session_state.get("global_voice_open", False):
        instr_text = (
            "ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳನ್ನು ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಕೇಳಿ."
            if current_lang == "ಕನ್ನಡ"
            else "Ask your farming questions in English or Kannada."
        )
        st.markdown(
            f'<p style="color:#355240; font-size:13px; font-weight:500; margin:2px 0 8px 0;">{instr_text}</p>',
            unsafe_allow_html=True,
        )
        spoken_global_query = render_voice_input(
            "global", current_lang, inline_feedback=False
        )

    if st.session_state.get("voice_err_global"):
        st.error(f"❌ {st.session_state['voice_err_global']}")
        retry_label = "🔄 ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ" if current_lang == "ಕನ್ನಡ" else "🔄 Retry"
        if st.button(retry_label, key="retry_btn_global"):
            st.session_state["voice_reset_global"] = st.session_state.get("voice_reset_global", 0) + 1
            st.session_state.pop("voice_hash_global", None)
            st.session_state.pop("voice_text_global", None)
            st.session_state.pop("voice_err_global", None)
            st.session_state.pop("global_voice_cache", None)
            st.rerun()

    if spoken_global_query:
        recognized_prefix = (
            "🗣️ ಗುರುತಿಸಿದ ಪಠ್ಯ:" if current_lang == "ಕನ್ನಡ" else "🗣️ Recognized Text:"
        )
        col_rec, col_clr = st.columns([5, 1])
        with col_rec:
            st.info(f"{recognized_prefix} {spoken_global_query}")
        with col_clr:
            clear_label = "✖ ತೆರವು" if current_lang == "ಕನ್ನಡ" else "✖ Clear"
            if st.button(clear_label, key="clear_global_voice"):
                st.session_state["voice_reset_global"] = st.session_state.get("voice_reset_global", 0) + 1
                st.session_state.pop("voice_hash_global", None)
                st.session_state.pop("voice_text_global", None)
                st.session_state.pop("voice_err_global", None)
                st.session_state.pop("global_voice_cache", None)
                st.rerun()

        handle_menu_voice_query(spoken_global_query, current_lang, page_key="global")

    return current_lang


language = render_global_header()


# ==============================
# HOME PAGE
# ==============================

# ==============================
# HOME PAGE
# ==============================
if st.session_state.page == "home":

    if language == "English":

        st.markdown("""
<div class="hero">
<div class="hero-content">

<div class="hero-label">
MULTILINGUAL AGRICULTURE PLATFORM
</div>

<div class="hero-title">
Smart Assistance<br>
for Modern Farming
</div>

<div class="hero-text">
Weather information, crop recommendations,
government schemes and farming guidance —
all in one place.
</div>

</div>
</div>
""", unsafe_allow_html=True)
        

        st.markdown(
            '<div class="section-title">What do you need today?</div>',
            unsafe_allow_html=True
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🌤</div>
                    <div class="card-title">
                        Weather
                    </div>
                    <div class="card-text">
                        Check local weather conditions.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c2:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🌱</div>
                    <div class="card-title">
                        Crop Recommendation
                    </div>
                    <div class="card-text">
                        Find suitable crops for your farm.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c3:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🏛</div>
                    <div class="card-title">
                        Government Schemes
                    </div>
                    <div class="card-text">
                        Discover schemes and farmer benefits.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c4:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🤖</div>
                    <div class="card-title">
                        AI Advisory
                    </div>
                    <div class="card-text">
                        Get intelligent farming guidance.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown("<br>", unsafe_allow_html=True)

        st.button(
            "Explore Services →",
            key="home_explore_en",
            on_click=navigate_to,
            args=("menu",),
        )


    else:

        st.markdown("""
<div class="hero">
<div class="hero-content">

<div class="hero-label">
ಬಹುಭಾಷಾ ಕೃಷಿ ವೇದಿಕೆ
</div>

<div class="hero-title">
ಆಧುನಿಕ ಕೃಷಿಗಾಗಿ<br>
ಸ್ಮಾರ್ಟ್ ಸಹಾಯ
</div>

<div class="hero-text">
ಹವಾಮಾನ ಮಾಹಿತಿ, ಬೆಳೆ ಶಿಫಾರಸು,
ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು ಮತ್ತು ಕೃಷಿ ಸಲಹೆ —
ಎಲ್ಲವೂ ಒಂದೇ ಸ್ಥಳದಲ್ಲಿ.
</div>

</div>
</div>
""", unsafe_allow_html=True)

        st.markdown(
            '<div class="section-title">ಇಂದು ನಿಮಗೆ ಏನು ಬೇಕು?</div>',
            unsafe_allow_html=True
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🌤</div>
                    <div class="card-title">
                        ಹವಾಮಾನ
                    </div>
                    <div class="card-text">
                        ಸ್ಥಳೀಯ ಹವಾಮಾನ ಪರಿಸ್ಥಿತಿ ಪರಿಶೀಲಿಸಿ.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c2:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🌱</div>
                    <div class="card-title">
                        ಬೆಳೆ ಶಿಫಾರಸು
                    </div>
                    <div class="card-text">
                        ನಿಮ್ಮ ಕೃಷಿಗೆ ಸೂಕ್ತ ಬೆಳೆಗಳನ್ನು ಹುಡುಕಿ.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c3:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🏛</div>
                    <div class="card-title">
                        ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು
                    </div>
                    <div class="card-text">
                        ಯೋಜನೆಗಳು ಮತ್ತು ರೈತರ ಪ್ರಯೋಜನಗಳನ್ನು ಹುಡುಕಿ.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c4:
            st.markdown(
                """
                <div class="service-card">
                    <div class="card-icon">🤖</div>
                    <div class="card-title">
                        ಸ್ಮಾರ್ಟ್ ಕೃಷಿ ಸಲಹೆ
                    </div>
                    <div class="card-text">
                        ಸ್ಮಾರ್ಟ್ ಕೃಷಿ ಮಾರ್ಗದರ್ಶನ ಪಡೆಯಿರಿ.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown("<br>", unsafe_allow_html=True)

        st.button(
            "ಸೇವೆಗಳನ್ನು ಅನ್ವೇಷಿಸಿ →",
            key="home_explore_kn",
            on_click=navigate_to,
            args=("menu",),
        )


# ==============================
# MENU PAGE
# ==============================

elif st.session_state.page == "menu":

    if language == "English":

        st.button(
            "← Back to Home",
            key="menu_back_en",
            use_container_width=True,
            on_click=navigate_to,
            args=("home",),
        )

        st.markdown(
            """
            <div class="section-title">
                Farmer Services
            </div>
            """,
            unsafe_allow_html=True
        )

        c1, c2, c3 = st.columns(3)

        with c1:
            st.button(
                "🌤 Weather Assistance",
                key="menu_weather_en",
                use_container_width=True,
                on_click=navigate_to,
                args=("weather",),
            )

        with c2:
            st.button(
                "🏛 Government Schemes",
                key="menu_schemes_en",
                use_container_width=True,
                on_click=navigate_to,
                args=("schemes",),
            )

        with c3:
            st.button(
                "🌱 Crop Recommendation",
                key="menu_crop_en",
                use_container_width=True,
                on_click=navigate_to,
                args=("crop",),
            )

    else:

        st.button(
            "← ಮುಖಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ",
            key="menu_back_kn",
            use_container_width=True,
            on_click=navigate_to,
            args=("home",),
        )

        st.markdown(
            """
            <div class="section-title">
                ರೈತರ ಸೇವೆಗಳು
            </div>
            """,
            unsafe_allow_html=True
        )

        c1, c2, c3 = st.columns(3)

        with c1:
            st.button(
                "🌤 ಹವಾಮಾನ ಸಹಾಯ",
                key="menu_weather_kn",
                use_container_width=True,
                on_click=navigate_to,
                args=("weather",),
            )

        with c2:
            st.button(
                "🏛 ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು",
                key="menu_schemes_kn",
                use_container_width=True,
                on_click=navigate_to,
                args=("schemes",),
            )

        with c3:
            st.button(
                "🌱 ಬೆಳೆ ಶಿಫಾರಸು",
                key="menu_crop_kn",
                use_container_width=True,
                on_click=navigate_to,
                args=("crop",),
            )
# ==============================
# WEATHER ASSISTANCE PAGE
# ==============================
elif st.session_state.page == "weather":

    # ==========================
    # GLOBAL LANGUAGE
    # ==========================

    language = st.session_state.language

    # ==========================
    # BACK BUTTON & LANGUAGE TEXT
    # ==========================

    if language == "English":
        back_btn = "⬅ Back to Menu"
    else:
        back_btn = "⬅ ಮೆನುಗೆ ಹಿಂತಿರುಗಿ"

    st.button(
        back_btn,
        key="weather_back_btn",
        on_click=navigate_to,
        args=("menu",),
    )

    if language == "English":

        render_service_hero(
            "WEATHER ASSISTANCE",
            "Check Your Local Weather",
            "Get current weather conditions and useful information for your location.",
            "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1400&q=85"
        )

        query_label = (
            "🎤 Ask Your Weather Question "
            "(Include city name)"
        )

        city_error = "❌ City not detected in your query."

        weather_warning = (
            "❓ Please ask a weather-related question."
        )

        analyzing_text = "🔍 Getting weather information..."

        voice_text = "🔊 Generating Voice Report..."

    else:

        render_service_hero(
            "ಹವಾಮಾನ ಸಹಾಯ",
            "ನಿಮ್ಮ ಸ್ಥಳೀಯ ಹವಾಮಾನ ಪರಿಶೀಲಿಸಿ",
            "ನಿಮ್ಮ ಸ್ಥಳದ ಪ್ರಸ್ತುತ ಹವಾಮಾನ ಮಾಹಿತಿ ಮತ್ತು ಪರಿಸ್ಥಿತಿಗಳನ್ನು ಪಡೆಯಿರಿ.",
            "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1400&q=85"
        )

        query_label = (
            "🎤 ನಿಮ್ಮ ಹವಾಮಾನ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ "
            "(ನಗರದ ಹೆಸರನ್ನು ಸೇರಿಸಿ)"
        )

        city_error = "❌ ನಗರವನ್ನು ಗುರುತಿಸಲಾಗಲಿಲ್ಲ."

        weather_warning = (
            "❓ ದಯವಿಟ್ಟು ಹವಾಮಾನ ಸಂಬಂಧಿತ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ."
        )

        analyzing_text = "🔍 ಹವಾಮಾನ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲಾಗುತ್ತಿದೆ..."

        voice_text = "🔊 ಧ್ವನಿ ವರದಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ..."

    st.markdown("---")

    # ==========================
    # QUESTION INPUT
    # ==========================

    query = st.text_input(query_label, key="weather_query_input")

    st.markdown("---")

    # ==========================
    # PROCESSING
    # ==========================

    if query:

        routing_query = translate_query_for_routing(query)

        intent = detect_intent(routing_query)

        if intent == "weather":

            city = extract_city(routing_query)

            if city:

                with st.spinner(analyzing_text):

                    response = get_weather(city)

                # ==========================
                # CHECK WEATHER RESPONSE
                # ==========================

                if not isinstance(response, dict):
                    err_msg = (
                        "❌ ಹವಾಮಾನ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."
                        if language == "ಕನ್ನಡ"
                        else "❌ Unable to retrieve weather information."
                    )
                    st.error(err_msg)

                else:

                    # ==========================
                    # EXTRACT WEATHER DATA
                    # ==========================

                    weather_text = (
                        f"Weather in {response['city']}\n\n"
                        f"Temperature: {response['temperature']}°C\n"
                        f"Condition: {response['condition']}\n"
                        f"Humidity: {response['humidity']}%\n"
                        f"Wind Speed: {response['wind_speed']} m/s\n"
                        f"Rainfall: {response['rainfall']} mm"
                    )

                    # ==========================
                    # ENGLISH OUTPUT
                    # ==========================

                    if language == "English":

                        st.success(weather_text)

                        speech_text = weather_text
                        lang_code = "en"

                    # ==========================
                    # KANNADA OUTPUT
                    # ==========================

                    else:

                        try:

                            speech_text = GoogleTranslator(
                                source="en",
                                target="kn"
                            ).translate(weather_text)

                            st.success(speech_text)

                            lang_code = "kn"

                        except Exception as e:

                            st.error(
                                "❌ ಕನ್ನಡ ಅನುವಾದ ವಿಫಲವಾಗಿದೆ."
                            )

                            speech_text = weather_text
                            lang_code = "en"

                    # ==========================
                    # VOICE OUTPUT
                    # ==========================

                    weather_audio_key = f"{query}:{language}"
                    should_autoplay = st.session_state.get("weather_autoplay_done") != weather_audio_key
                    st.session_state["weather_autoplay_done"] = weather_audio_key

                    with st.spinner(voice_text):
                        speak_text(
                            speech_text,
                            lang_code,
                            "weather_report.mp3",
                            autoplay=should_autoplay,
                        )

            else:

                st.error(city_error)

        else:

            st.warning(weather_warning)

# ==============================
# GOVERNMENT SCHEMES PAGE
# ==============================
elif st.session_state.page == "schemes":

    language = st.session_state.language

    back_button = "⬅ Back to Menu" if language == "English" else "⬅ ಮೆನುಗೆ ಹಿಂತಿರುಗಿ"
    st.button(
        back_button,
        key="schemes_back_btn",
        on_click=navigate_to,
        args=("menu",),
    )

    if language == "English":
        render_service_hero(
            "FARMER SUPPORT",
            "Government Schemes",
            "Discover verified agriculture schemes and official application links.",
            "https://commons.wikimedia.org/wiki/Special:Redirect/file/P.%20Chidambaram%20handing%20over%20the%20policy%20papers%20and%20card%20to%20a%20farmer%2C%20at%20the%20launch%20of%20the%20Mediclaim%20facility%20for%20Farmers%2C%20under%20the%20Dena%20Kisan%20Credit%20Card%20Scheme%2C%20in%20New%20Delhi.%20The%20Minister%20of%20State%20for%20Finance%20%281%29.jpg?utm_source=chatgpt.com"
        )
        query_label = "🎤 Enter Scheme Name or Details (e.g., PM Kisan, Crop Insurance)"
        portal_text = "🌐 Browse more live government schemes"
        list_title = "Current farmer-focused schemes"
        empty_text = "❌ No verified matching scheme found. Try PM Kisan, crop insurance, KCC, PM-KUSUM, soil health, AIF, or natural farming."
    else:
        render_service_hero(
            "ರೈತ ಸಹಾಯ",
            "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು",
            "ಪರಿಶೀಲಿಸಿದ ಕೃಷಿ ಯೋಜನೆಗಳು ಮತ್ತು ಅಧಿಕೃತ ಅರ್ಜಿ ಲಿಂಕ್‌ಗಳನ್ನು ಹುಡುಕಿ.",
            "https://commons.wikimedia.org/wiki/Special:Redirect/file/P.%20Chidambaram%20handing%20over%20the%20policy%20papers%20and%20card%20to%20a%20farmer%2C%20at%20the%20launch%20of%20the%20Mediclaim%20facility%20for%20Farmers%2C%20under%20the%20Dena%20Kisan%20Credit%20Card%20Scheme%2C%20in%20New%20Delhi.%20The%20Minister%20of%20State%20for%20Finance%20%281%29.jpg?utm_source=chatgpt.com"
        )
        query_label = "🎤 ಯೋಜನೆಯ ಹೆಸರು ಅಥವಾ ವಿವರಗಳನ್ನು ನಮೂದಿಸಿ (ಉದಾ: PM Kisan, Crop Insurance)"
        portal_text = "🌐 ಇನ್ನಷ್ಟು ಲೈವ್ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ನೋಡಿ"
        list_title = "ಪ್ರಸ್ತುತ ರೈತರಿಗೆ ಸಂಬಂಧಿಸಿದ ಯೋಜನೆಗಳು"
        empty_text = "❌ ಹೊಂದುವ ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆ ಕಂಡುಬಂದಿಲ್ಲ. PM Kisan, Crop Insurance, KCC, PM-KUSUM ಅಥವಾ Soil Health ಪ್ರಯತ್ನಿಸಿ."

    st.markdown("---")

    # Live official discovery layer. The app does not scrape myScheme; it
    # sends the farmer to the official portal, which is maintained by the
    # Government of India and contains the complete current scheme database.
    st.info(get_live_portal_note(language))
    st.link_button(portal_text, get_live_portal_url())

    query = st.text_input(query_label, key="scheme_query_input")

    if query:
        routing_query = translate_query_for_routing(query)
        scheme = get_scheme_info(routing_query)

        if scheme:
            if language == "English":
                speech_text = format_scheme(scheme, "English")
                lang_code = "en"
                st.success(speech_text)
                voice_spinner = "🔊 Generating Voice Report..."
                voice_fail = "🔊 Voice generation failed."
            else:
                speech_text = format_scheme(scheme, "ಕನ್ನಡ")
                lang_code = "kn"
                st.success(speech_text)
                voice_spinner = "🔊 ಧ್ವನಿ ವರದಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ..."
                voice_fail = "🔊 ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲು ವಿಫಲವಾಗಿದೆ."

            with st.spinner(voice_spinner):
                try:
                    tts = gTTS(text=speech_text, lang=lang_code)
                    tts.save("scheme_report.mp3")
                    autoplay_audio("scheme_report.mp3")
                except Exception:
                    st.warning(voice_fail)
        else:
            if language == "English":
                st.error(empty_text)
            else:
                st.error(empty_text)

    st.markdown("---")
    st.subheader(list_title)

    link_label = (
        "🔗 ಅಧಿಕೃತ ವಿವರಗಳು / ಅರ್ಜಿ"
        if language == "ಕನ್ನಡ"
        else "🔗 Official details / application"
    )
    portal_caption = (
        "🌐 ಸಂಪೂರ್ಣ ಲೈವ್ ಯೋಜನೆಗಳ ಡೇಟಾಬೇಸ್: ಅಧಿಕೃತ myScheme ಪೋರ್ಟಲ್"
        if language == "ಕನ್ನಡ"
        else "🌐 Complete live scheme database: official myScheme portal"
    )

    # Show the verified local catalog so farmers can tap a known scheme name.
    for scheme in get_all_schemes(language):
        st.markdown(f"**🏛 {scheme['name']}**")
        st.caption(scheme["benefit"])
        st.markdown(f"[{link_label}]({scheme['url']})")

    st.markdown("---")
    st.caption(portal_caption)

# ==============================
# CROP RECOMMENDATION PAGE
# ==============================
elif st.session_state.page == "crop":

    t = CROP_TEXT[language]

    st.button(
        t["back"],
        key="crop_back_btn",
        on_click=navigate_to,
        args=("menu",),
    )

    if language == "English":
        render_service_hero(
            "SMART CROP ADVISORY",
            "Crop Recommendation",
            "Find suitable crops based on soil nutrients and local conditions.",
            "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1400&q=85"
        )
    else:
        render_service_hero(
            "ಸ್ಮಾರ್ಟ್ ಬೆಳೆ ಸಲಹೆ",
            "ಬೆಳೆ ಶಿಫಾರಸು",
            "ಮಣ್ಣಿನ ಪೋಷಕಾಂಶಗಳು ಮತ್ತು ಸ್ಥಳೀಯ ಪರಿಸ್ಥಿತಿಗಳ ಆಧಾರದ ಮೇಲೆ ಸೂಕ್ತ ಬೆಳೆಗಳನ್ನು ಹುಡುಕಿ.",
            "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1400&q=85"
        )

    # City
    city = st.text_input(t["city"], key="crop_city_input")

    # Soil
    soil_type = st.selectbox(
        t["soil"],
        [
            "Black Soil",
            "Red Soil",
            "Red Loamy Soil",
            "Laterite Soil",
            "Alluvial Soil",
            "Sandy Soil",
            "Clayey Soil",
        ],
        format_func=lambda s: SOIL_NAMES_KN.get(s, s) if language == "ಕನ್ನಡ" else s,
    )

    # Soil nutrient section
    st.subheader(t["nutrient"])

    N = st.number_input(
        t["nitrogen"],
        min_value=0.0,
        max_value=140.0,
        value=50.0
    )

    P = st.number_input(
        t["phosphorus"],
        min_value=0.0,
        max_value=145.0,
        value=50.0
    )

    K = st.number_input(
        t["potassium"],
        min_value=0.0,
        max_value=205.0,
        value=50.0
    )

    ph = st.number_input(
        t["ph"],
        min_value=3.5,
        max_value=10.0,
        value=6.5
    )

    # ==============================
    # RECOMMEND CROP
    # ==============================

    current_inputs = (
        city.strip(),
        soil_type,
        float(N),
        float(P),
        float(K),
        float(ph),
    )

    if st.button(t["recommend"]):

        if city.strip() == "":
            st.session_state.pop("crop_advisory_cache", None)
            st.session_state.pop("crop_autoplay_pending", None)
            st.error(t["weather_error"])

        else:

            with st.spinner(t["analyzing"]):

                advisory = recommend_crop_advisory(
                    city,
                    soil_type,
                    N,
                    P,
                    K,
                    ph,
                    language
                )

            if not advisory.get("success"):
                st.session_state.pop("crop_advisory_cache", None)
                st.session_state.pop("crop_autoplay_pending", None)
                st.error(advisory.get("error", "❌ Unable to recommend crop."))
            else:
                st.session_state["crop_advisory_cache"] = {
                    "advisory": advisory,
                    "inputs_key": current_inputs,
                    "lang": language,
                }
                st.session_state["crop_autoplay_pending"] = True

    cached_crop = st.session_state.get("crop_advisory_cache")
    if cached_crop and cached_crop.get("inputs_key") != current_inputs:
        st.session_state.pop("crop_advisory_cache", None)
        st.session_state.pop("crop_autoplay_pending", None)
        cached_crop = None

    if cached_crop and cached_crop.get("advisory"):
        advisory = cached_crop["advisory"]
        # Re-render in active UI language if user switched language after submitting
        if cached_crop.get("lang") != language:
            inp = advisory["inputs"]
            refreshed = recommend_crop_advisory(
                inp["city"],
                inp["soil_type"],
                inp["N"],
                inp["P"],
                inp["K"],
                inp["ph"],
                language,
                weather_fetcher=lambda _c: {
                    "city": inp["city"],
                    "temperature": inp["temperature"],
                    "humidity": inp["humidity"],
                    "rainfall": inp["rainfall"],
                    "condition": inp["condition"],
                    "advice": advisory["weather_advisory"].get("advice", ""),
                },
            )
            if refreshed.get("success"):
                advisory = refreshed
                st.session_state["crop_advisory_cache"] = {
                    "advisory": advisory,
                    "inputs_key": current_inputs,
                    "lang": language,
                }

        is_kn = language == "ಕನ್ನಡ"
        inp = advisory["inputs"]

        st.markdown("---")
        top3_heading = "🌾 ಮೊದಲ 3 ಬೆಳೆ ಶಿಫಾರಸುಗಳು" if is_kn else "🌾 Top 3 Crop Recommendations"
        st.subheader(top3_heading)
        st.caption(advisory["model_info"]["note"])

        for rec in advisory["top_3"]:
            if is_kn:
                card_text = (
                    f"**ಶ್ರೇಣಿ {rec['rank']}: 🌱 {rec['crop_display']}** — ಮಾದರಿ ಸ್ಕೋರ್: `{rec['model_score_display']}`\n\n"
                    f"{rec['explanation']}"
                )
            else:
                card_text = (
                    f"**Rank {rec['rank']}: 🌱 {rec['crop_display']}** — Model score: `{rec['model_score_display']}`\n\n"
                    f"{rec['explanation']}"
                )

            if rec["rank"] == 1:
                st.success(card_text)
            else:
                st.info(card_text)

        col_soil, col_weather = st.columns(2)
        soil_adv = advisory["soil_advisory"]
        weather_adv = advisory["weather_advisory"]

        with col_soil:
            st.subheader("🪨 ಮಣ್ಣಿನ ಸೂಕ್ತತೆ" if is_kn else "🪨 Soil Suitability")
            crops_joined = ", ".join(soil_adv["typical_dataset_crops"])
            if is_kn:
                st.markdown(
                    f"**{soil_adv['soil_type']}** — {soil_adv['guidance']}\n\n"
                    f"**ಸೂಕ್ತ ಬೆಳೆಗಳು:** {crops_joined}"
                )
            else:
                st.markdown(
                    f"**{soil_adv['soil_type']}** — {soil_adv['guidance']}\n\n"
                    f"**Suited crops:** {crops_joined}"
                )
            st.caption(soil_adv["disclaimer"])

        with col_weather:
            st.subheader("🌤 ಹವಾಮಾನ" if is_kn else "🌤 Weather")
            if is_kn:
                st.markdown(
                    f"📍 **{weather_adv['city']}** | {weather_adv['temperature']}°C | ತೇವಾಂಶ {weather_adv['humidity']}% | ಮಳೆ {weather_adv['rainfall']} mm ({weather_adv['condition']})\n\n"
                    f"**ಸಲಹೆ:** {weather_adv['advice']}"
                )
            else:
                st.markdown(
                    f"📍 **{weather_adv['city']}** | {weather_adv['temperature']}°C | Humidity {weather_adv['humidity']}% | Rain {weather_adv['rainfall']} mm ({weather_adv['condition']})\n\n"
                    f"**Advice:** {weather_adv['advice']}"
                )

        fert_adv = advisory["fertilizer_advisory"]
        st.subheader("🧪 ಪೋಷಕಾಂಶ ಸಲಹೆ" if is_kn else "🧪 Nutrient Advisory")
        st.markdown(f"**{fert_adv['short_status']}**\n\n{fert_adv['short_roles']}")
        st.caption(f"ℹ️ {fert_adv['short_disclaimer']}")

        if is_kn:
            st.caption(
                f"ಇನ್‌ಪುಟ್‌ಗಳು: N={inp['N']} | P={inp['P']} | K={inp['K']} | pH={inp['ph']} | ತಾಪಮಾನ={inp['temperature']}°C | ತೇವಾಂಶ={inp['humidity']}% | ಮಳೆ={inp['rainfall']} mm"
            )
        else:
            st.caption(
                f"Inputs: N={inp['N']} | P={inp['P']} | K={inp['K']} | pH={inp['ph']} | Temp={inp['temperature']}°C | Humidity={inp['humidity']}% | Rain={inp['rainfall']} mm"
            )

        # Voice Output (generate once per query+language, autoplay once on submit)
        should_autoplay = st.session_state.pop("crop_autoplay_pending", False)
        lang_code = "kn" if is_kn else "en"
        crop_audio_key = f"{inp['city']}:{inp['soil_type']}:{inp['N']}:{inp['P']}:{inp['K']}:{inp['ph']}:{language}"
        if st.session_state.get("crop_audio_done") != crop_audio_key or not os.path.exists("crop_report.mp3"):
            crop_voice_spinner = (
                "🔊 ಧ್ವನಿ ವರದಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ..."
                if is_kn
                else "🔊 Generating Voice Report..."
            )
            with st.spinner(crop_voice_spinner):
                ok = speak_text(
                    advisory["speech_text"],
                    lang_code,
                    "crop_report.mp3",
                    autoplay=should_autoplay,
                )
            if ok:
                st.session_state["crop_audio_done"] = crop_audio_key
        else:
            autoplay_audio("crop_report.mp3", autoplay=should_autoplay)