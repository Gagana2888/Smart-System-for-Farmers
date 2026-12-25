"""Translation and Text-to-Speech (TTS) utilities using edge-tts neural voices with gTTS fallback."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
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

CAMERA_GREETING_EN = "Hello! Please show your crop to the camera."
CAMERA_GREETING_KN = "ನಮಸ್ಕಾರ! ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆಯನ್ನು ಕ್ಯಾಮೆರಾಗೆ ತೋರಿಸಿ."

NO_CROP_PROMPT_EN = "No crop detected. Please hold a plant or leaf closer to the camera."
NO_CROP_PROMPT_KN = "ಬೆಳೆ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಸಸ್ಯ ಅಥವಾ ಎಲೆಯನ್ನು ಕ್ಯಾಮೆರಾ ಹತ್ತಿರ ಹಿಡಿಯಿರಿ."

_MAX_GENERATED_AUDIO_FILES = 24

# Natural Indian AI neural voices (Microsoft Edge Neural TTS via edge-tts)
EDGE_TTS_VOICES = {
    "kn": "kn-IN-GaganNeural",
    "en": "en-IN-PrabhatNeural",
    "hi": "hi-IN-MadhurNeural",
    "te": "te-IN-MohanNeural",
    "ta": "ta-IN-ValluvarNeural",
    "mr": "mr-IN-ManoharNeural",
    "bn": "bn-IN-BashkarNeural",
    "gu": "gu-IN-NiranjanNeural",
    "ml": "ml-IN-MidhunNeural",
    "ur": "ur-IN-SalmanNeural",
}
DEFAULT_EDGE_VOICE = "en-IN-PrabhatNeural"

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

# Safe gTTS language codes (fallback when edge-tts or rare codes are unavailable)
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


def get_edge_voice(language_or_code: str) -> Optional[str]:
    """Return the mapped Indian neural edge-tts voice for a language/code, or None."""
    code = get_lang_code(language_or_code)
    return EDGE_TTS_VOICES.get(code)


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
    """Keep generated report MP3 directory bounded without touching cached prompt audio."""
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


async def _edge_tts_save_async(text: str, voice: str, target_path: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(target_path))


def _synthesize_edge_tts(text: str, voice: str, target_path: Path) -> bool:
    """Synthesize natural neural audio via edge-tts safely from sync or async contexts."""
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        logger.warning("edge-tts is not installed; falling back to gTTS.")
        return False

    try:
        try:
            asyncio.get_running_loop()
            in_loop = True
        except RuntimeError:
            in_loop = False

        if in_loop:
            with ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(
                    lambda: asyncio.run(_edge_tts_save_async(text, voice, target_path))
                ).result(timeout=20)
        else:
            asyncio.run(_edge_tts_save_async(text, voice, target_path))

        return target_path.exists() and target_path.stat().st_size > 0
    except Exception as exc:
        logger.warning("edge-tts generation failed (voice=%s): %s", voice, exc)
        if target_path.exists():
            try:
                if target_path.stat().st_size == 0:
                    target_path.unlink()
            except OSError:
                pass
        return False


def _synthesize_gtts(text: str, tts_lang: str, target_path: Path) -> bool:
    """Synthesize fallback MP3 via gTTS."""
    try:
        from gtts import gTTS
    except ImportError:
        logger.warning("gTTS is not installed; skipping fallback audio generation.")
        return False

    try:
        tts = gTTS(text=text, lang=tts_lang, slow=False)
        tts.save(str(target_path))
        return target_path.exists() and target_path.stat().st_size > 0
    except Exception as exc:
        logger.warning("gTTS generation failed (lang=%s): %s", tts_lang, exc)
        return False


def generate_audio(
    text: str,
    lang_code: str,
    filename: str,
    unique: bool = False,
) -> Optional[str]:
    """Generate an MP3 file in assets/audio using edge-tts neural voices with graceful fallback."""
    spoken_text = clean_text_for_tts(text)
    if not spoken_text:
        return None

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    if unique:
        stem = Path(filename).stem
        suffix = Path(filename).suffix or ".mp3"
        final_name = f"{stem}_{uuid.uuid4().hex[:8]}{suffix}"
    else:
        final_name = filename

    target_path = AUDIO_DIR / final_name
    code = get_lang_code(lang_code)
    edge_voice = EDGE_TTS_VOICES.get(code)
    tts_lang = get_tts_lang_code(code)

    generated = False
    if edge_voice:
        # Primary: natural Indian neural voice via edge-tts
        generated = _synthesize_edge_tts(spoken_text, edge_voice, target_path)
        if not generated:
            # Secondary fallback: gTTS for same language
            generated = _synthesize_gtts(spoken_text, tts_lang, target_path)
    else:
        # Languages without a mapped edge-tts voice: try gTTS native code first
        generated = _synthesize_gtts(spoken_text, tts_lang, target_path)
        if not generated:
            generated = _synthesize_edge_tts(spoken_text, DEFAULT_EDGE_VOICE, target_path)

    if not generated and code != "en":
        # Final English neural / gTTS fallback
        generated = _synthesize_edge_tts(spoken_text, DEFAULT_EDGE_VOICE, target_path)
        if not generated:
            generated = _synthesize_gtts(spoken_text, "en", target_path)

    if not generated:
        return None

    if unique:
        _cleanup_old_reports()
    return final_name


def _ensure_cached_prompt_audio(
    cache_prefix: str,
    text_en: str,
    text_kn: str,
    language: str = "English",
    pretranslated_text: Optional[str] = None,
) -> Optional[str]:
    """Generate and cache a neural prompt clip per language for instant camera playback."""
    code = get_lang_code(language)
    filename = f"{cache_prefix}_{code}.mp3"
    target_path = AUDIO_DIR / filename
    if target_path.exists() and target_path.stat().st_size > 0:
        return filename

    if pretranslated_text and pretranslated_text.strip():
        spoken = pretranslated_text.strip()
        target_code = code
    elif code == "kn":
        spoken = text_kn
        target_code = "kn"
    elif code == "en":
        spoken = text_en
        target_code = "en"
    else:
        translated, ok = translate_text(text_en, source="en", target=code)
        spoken = translated if ok else text_en
        target_code = code if ok else "en"

    return generate_audio(text=spoken, lang_code=target_code, filename=filename, unique=False)


def ensure_camera_greeting_audio(language: str = "English") -> Optional[str]:
    """Ensure the natural neural camera greeting prompt exists for the requested language."""
    return _ensure_cached_prompt_audio(
        cache_prefix="camera_greet",
        text_en=CAMERA_GREETING_EN,
        text_kn=CAMERA_GREETING_KN,
        language=language,
    )


def ensure_no_crop_audio(
    language: str = "English",
    localized_text: Optional[str] = None,
) -> Optional[str]:
    """Ensure the neural 'No crop detected' voice prompt exists for the requested language."""
    return _ensure_cached_prompt_audio(
        cache_prefix="camera_no_crop",
        text_en=NO_CROP_PROMPT_EN,
        text_kn=NO_CROP_PROMPT_KN,
        language=language,
        pretranslated_text=localized_text,
    )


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
    if target_path.exists() and target_path.stat().st_size > 0:
        return filename

    return generate_audio(text=text, lang_code=lang_code, filename=filename, unique=False)
