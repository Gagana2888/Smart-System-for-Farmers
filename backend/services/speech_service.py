"""Translation and Text-to-Speech (TTS) utilities with lazy optional imports."""

import logging
from pathlib import Path
import re
from typing import Optional, Tuple
import uuid

from backend.config import AUDIO_DIR

logger = logging.getLogger(__name__)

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

_MAX_GENERATED_AUDIO_FILES = 24

# All 17 languages: English, Hindi + 15 Indian currency note panel languages
LANGUAGE_CODES = {
    "English": "en",
    "Hindi": "hi",
    "हिन्दी": "hi",
    "Assamese": "as",
    "অসমীয়া": "as",
    "Bengali": "bn",
    "বাংলা": "bn",
    "Gujarati": "gu",
    "ગુજરાતી": "gu",
    "Kannada": "kn",
    "ಕನ್ನಡ": "kn",
    "Kashmiri": "ks",
    "کٲشُر": "ks",
    "Konkani": "gom",
    "कोंकणी": "gom",
    "Malayalam": "ml",
    "മലയാളം": "ml",
    "Marathi": "mr",
    "मराठी": "mr",
    "Nepali": "ne",
    "नेपाली": "ne",
    "Odia": "or",
    "ଓଡ଼ିଆ": "or",
    "Punjabi": "pa",
    "ਪੰਜਾਬੀ": "pa",
    "Sanskrit": "sa",
    "संस्कृतम्": "sa",
    "Tamil": "ta",
    "தமிழ்": "ta",
    "Telugu": "te",
    "తెలుగు": "te",
    "Urdu": "ur",
    "اردو": "ur",
    # Direct ISO codes
    "en": "en",
    "hi": "hi",
    "as": "as",
    "bn": "bn",
    "gu": "gu",
    "kn": "kn",
    "ks": "ks",
    "gom": "gom",
    "kok": "gom",
    "ml": "ml",
    "mr": "mr",
    "ne": "ne",
    "or": "or",
    "pa": "pa",
    "sa": "sa",
    "ta": "ta",
    "te": "te",
    "ur": "ur",
}

# Safe gTTS language codes (fallback to 'en' when gTTS doesn't support a rare code)
_GTTS_FALLBACK_MAP = {
    "as": "bn",
    "ks": "ur",
    "gom": "mr",
    "or": "hi",
    "sa": "hi",
}


def get_lang_code(language: str) -> str:
    """Map UI language name or code to translation ISO code (defaults to 'en')."""
    if not language:
        return "en"
    return LANGUAGE_CODES.get(language.strip(), "en")


def get_tts_lang_code(lang_code: str) -> str:
    """Map ISO code to a gTTS-compatible language code."""
    return _GTTS_FALLBACK_MAP.get(lang_code, lang_code)


def needs_translation_to_english(text: str, language: str) -> bool:
    """Return True only when the text contains non-ASCII characters (e.g. Indic scripts)."""
    if not text or get_lang_code(language) == "en":
        return False
    return any(ord(ch) >= 128 for ch in text)


def translate_text(text: str, source: str = "en", target: str = "kn") -> Tuple[str, bool]:
    """Translate text safely, returning (translated_or_original, success_flag)."""
    if not text or source == target:
        return text or "", True
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        logger.warning("deep-translator is not installed; skipping %s->%s translation.", source, target)
        return text, False

    try:
        translated = GoogleTranslator(source=source, target=target).translate(text)
        return translated or text, bool(translated)
    except Exception as exc:
        logger.warning("Translation failed (%s->%s): %s", source, target, exc)
        return text, False


def translate_to_english(text: str, language: str) -> Tuple[str, bool]:
    """Translate non-ASCII queries (any Indic script) to English; pass ASCII through instantly."""
    if not needs_translation_to_english(text, language):
        return text, True
    if any("\u0c80" <= ch <= "\u0cff" for ch in text):
        source = "kn"
    elif any("\u0c00" <= ch <= "\u0c7f" for ch in text):
        source = "te"
    elif any("\u0b80" <= ch <= "\u0bff" for ch in text):
        source = "ta"
    elif any("\u0d00" <= ch <= "\u0d7f" for ch in text):
        source = "ml"
    elif any("\u0980" <= ch <= "\u09ff" for ch in text):
        source = get_lang_code(language) if get_lang_code(language) in ("as", "bn") else "bn"
    elif any("\u0a80" <= ch <= "\u0aff" for ch in text):
        source = "gu"
    elif any("\u0b00" <= ch <= "\u0b7f" for ch in text):
        source = "or"
    elif any("\u0a00" <= ch <= "\u0a7f" for ch in text):
        source = "pa"
    elif any("\u0600" <= ch <= "\u06ff" for ch in text):
        source = get_lang_code(language) if get_lang_code(language) in ("ur", "ks") else "ur"
    elif any("\u0900" <= ch <= "\u097f" for ch in text):
        code = get_lang_code(language)
        source = code if code in ("hi", "mr", "ne", "sa", "gom") else "hi"
    else:
        source = "auto"
    return translate_text(text, source=source, target="en")


def _cleanup_old_reports() -> None:
    """Keep generated report MP3 directory bounded without touching welcome audio."""
    try:
        reports = sorted(
            (p for p in AUDIO_DIR.glob("*_report*.mp3") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for stale in reports[_MAX_GENERATED_AUDIO_FILES:]:
            try:
                stale.unlink()
            except OSError:
                pass
    except OSError:
        pass


_NOTE_LINE_RE = re.compile(
    r"(?im)^[\s\*\-#•>ℹ️⚠️🏛🔗]*(?:"
    r"note|disclaimer|tip|important|warning|footnote|"
    r"ಗಮನಿಸಿ|ಸೂಚನೆ|ಸಲಹೆ|"
    r"नोट|टिप्पणी|सुझाव|चेतावनी|"
    r"గమనిక|సూచన|ముఖ్య గమనిక|"
    r"குறிப்பு|ശ്രദ്ധിക്കുക"
    r")\s*[:：\-—].*$"
)
_INLINE_NOTE_RE = re.compile(
    r"(?is)(?:^|\s)(?:"
    r"note|disclaimer|tip|footnote|"
    r"ಗಮನಿಸಿ|ಸೂಚನೆ|ಸಲಹೆ|"
    r"नोट|टिप्पणी|सुझाव|"
    r"గమనిక|సూచన|குறிப்பு"
    r")\s*[:：]\s*.*$"
)
_PAREN_NOTE_RE = re.compile(
    r"(?i)\(\s*(?:note|disclaimer|tip|general guidance|ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ)[^)]*\)"
)
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_LINK_LABEL_RE = re.compile(
    r"(?im)^.*(?:official details / application|ಅಧಿಕೃತ ವಿವರಗಳು / ಅರ್ಜಿ).*$"
)
_MARKDOWN_SYMBOLS_RE = re.compile(r"[*#`_~•]+")


def clean_text_for_tts(text: str) -> str:
    """Strip notes, disclaimers, tips, URLs, and markdown symbols before TTS synthesis."""
    if not text:
        return ""

    kept_lines = []
    for raw_line in str(text).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _NOTE_LINE_RE.match(line) or _LINK_LABEL_RE.match(line):
            continue
        # Remove inline trailing note clauses, parenthetical disclaimers, and URLs
        line = _PAREN_NOTE_RE.sub("", line)
        line = _URL_RE.sub("", line)
        line = _INLINE_NOTE_RE.sub("", line)
        line = _MARKDOWN_SYMBOLS_RE.sub(" ", line)
        line = re.sub(r"\s{2,}", " ", line).strip(" \t-•:")
        if line:
            kept_lines.append(line)

    cleaned = ". ".join(kept_lines)
    cleaned = re.sub(r"([.!?।])\s*\.", r"\1", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def generate_audio(
    text: str,
    lang_code: str,
    filename: str,
    unique: bool = False,
) -> Optional[str]:
    """Generate an MP3 file in assets/audio and return the filename, or None on failure."""
    spoken_text = clean_text_for_tts(text)
    if not spoken_text:
        return None

    try:
        from gtts import gTTS
    except ImportError:
        logger.warning("gTTS is not installed; skipping audio generation for %s.", filename)
        return None

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    if unique:
        stem = Path(filename).stem
        suffix = Path(filename).suffix or ".mp3"
        final_name = f"{stem}_{uuid.uuid4().hex[:8]}{suffix}"
    else:
        final_name = filename

    tts_lang = get_tts_lang_code(lang_code)
    target_path = AUDIO_DIR / final_name
    try:
        tts = gTTS(text=spoken_text, lang=tts_lang, slow=False)
        tts.save(str(target_path))
        if unique:
            _cleanup_old_reports()
        return final_name
    except Exception as exc:
        logger.warning("TTS generation failed (%s->%s, %s): %s", lang_code, tts_lang, final_name, exc)
        if tts_lang != "en":
            try:
                tts = gTTS(text=spoken_text, lang="en", slow=False)
                tts.save(str(target_path))
                if unique:
                    _cleanup_old_reports()
                return final_name
            except Exception as fallback_exc:
                logger.warning("TTS English fallback failed: %s", fallback_exc)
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

    return generate_audio(text=text, lang_code=lang_code, filename=filename, unique=False)
