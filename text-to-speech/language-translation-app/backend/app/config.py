"""App configuration."""
import os
from pathlib import Path

# Load .env from backend/ or project root
for _p in [Path(__file__).parent.parent / ".env", Path(__file__).parent.parent.parent / ".env"]:
    if _p.exists():
        from dotenv import load_dotenv
        load_dotenv(_p)
        break

# Target languages: translation + TTS. These 15 are a subset of Lightning
# v3.1 Pro's 31-language catalog (Pro model card). Dutch (`nl`) accepts the
# Pro language code; voices are still chosen from the live get_voices list.
TARGET_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "gu": "Gujarati",
    "bn": "Bengali",
    "mr": "Marathi",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "it": "Italian",
    "pl": "Polish",
    "nl": "Dutch",
    "ru": "Russian",
    "ar": "Arabic",
}

# Source languages: broader set for input (Google Translate supports 100+)
SOURCE_LANGUAGES = {
    **TARGET_LANGUAGES,
    "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)",
    "ja": "Japanese",
    "ko": "Korean",
    "pt": "Portuguese",
    "vi": "Vietnamese",
    "th": "Thai",
    "id": "Indonesian",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "sv": "Swedish",
    "cs": "Czech",
    "el": "Greek",
    "hu": "Hungarian",
    "ro": "Romanian",
    "da": "Danish",
    "fi": "Finnish",
    "no": "Norwegian",
    "bg": "Bulgarian",
    "hr": "Croatian",
    "sk": "Slovak",
    "tl": "Filipino",
}

# Speech input: languages in both Pulse STT and the Lightning v3.1 Pro catalog.
# Swedish (`sv`) is accepted on Pro; voices are filtered from the live list.
SPEECH_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "gu": "Gujarati",
    "bn": "Bengali",
    "mr": "Marathi",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "it": "Italian",
    "pl": "Polish",
    "nl": "Dutch",
    "ru": "Russian",
    "sv": "Swedish",
}

SUPPORTED_LANGUAGES = TARGET_LANGUAGES

SMALLEST_API_KEY = os.getenv("SMALLEST_API_KEY", "")
DEFAULT_VOICE_ID = "blake"
