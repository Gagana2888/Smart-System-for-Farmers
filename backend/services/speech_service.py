"""Translation and Text-to-Speech (TTS) utilities."""

from typing import Optional, Tuple
from deep_translator import GoogleTranslator
from gtts import gTTS

from backend.config import AUDIO_DIR

WELCOME_TEXT_EN = (
    "Welcome to Farmer Assist. "
    "You can get weather information, "
    "crop recommendations, and government scheme information here."
)

WELCOME_TEXT_KN = (
    "ರೈತ ಸಹಾಯ ವ್ಯವಸ್ಥೆಗೆ ಸ್ವಾಗತ. "
    "ನಿಮ್ಮ ಕೃಷಿಗೆ ಅಗತ್ಯವಾದ ಹವಾಮಾನ ಮಾಹಿತಿ, "
    "ಬೆಳೆ ಶಿಫಾರಸುಗಳು ಮತ್ತು ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ವಿವರಗಳನ್ನು "
    "ಇಲ್ಲಿ ಪಡೆಯಬಹುದು. "
    "ನಿಮಗೆ ಬೇಕಾದ ಸೇವೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ."
)


def translate_text(text: str, source: str = "en", target: str = "kn") -> Tuple[str, bool]:
    """Translate text safely, returning (translated_or_original, success_flag)."""
    if not text:
        return "", True
    try:
        translated = GoogleTranslator(source=source, target=target).translate(text)
        return translated or text, True
    except Exception:
        return text, False


def generate_audio(text: str, lang_code: str, filename: str) -> Optional[str]:
    """Generate an MP3 file in assets/audio and return the filename, or None on failure."""
    if not text:
        return None
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    target_path = AUDIO_DIR / filename
    try:
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(str(target_path))
        return filename
    except Exception:
        return None


def ensure_welcome_audio(language: str = "English") -> Optional[str]:
    """Ensure the English or Kannada welcome MP3 exists and return its filename."""
    if language == "ಕನ್ನಡ":
        filename = "welcome_kn_native.mp3"
        text = WELCOME_TEXT_KN
        lang_code = "kn"
    else:
        filename = "welcome.mp3"
        text = WELCOME_TEXT_EN
        lang_code = "en"

    target_path = AUDIO_DIR / filename
    if target_path.exists():
        return filename

    return generate_audio(text=text, lang_code=lang_code, filename=filename)
