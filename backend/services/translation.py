"""Language detection and multilingual translation (English, Hindi, Kannada)."""

from __future__ import annotations

import logging
import re
from typing import Literal

logger = logging.getLogger(__name__)

SupportedLang = Literal["en", "hi", "kn"]

KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")


def detect_language(text: str, default: SupportedLang = "en") -> SupportedLang:
    """Detect whether text is Kannada ('kn'), Hindi ('hi'), or English ('en')."""
    if not text or not text.strip():
        return default

    if KANNADA_RE.search(text):
        return "kn"
    if DEVANAGARI_RE.search(text):
        return "hi"

    try:
        from langdetect import detect

        detected = detect(text)
        if detected in ("kn", "hi", "en"):
            return detected  # type: ignore[return-value]
    except Exception:
        pass

    return default


def translate_text(text: str, target_lang: str, source_lang: str = "auto") -> str:
    """Translate text into 'en', 'hi', or 'kn' using deep-translator or Gemini fallback."""
    if not text or not text.strip():
        return text
    if target_lang not in ("en", "hi", "kn"):
        return text
    if source_lang == target_lang:
        return text

    try:
        from deep_translator import GoogleTranslator

        translated = GoogleTranslator(source=source_lang, target=target_lang).translate(text[:4500])
        if translated:
            return translated
    except Exception as exc:
        logger.warning("deep-translator failed (%s -> %s): %s", source_lang, target_lang, exc)

    # Fallback via Gemini if configured
    try:
        from backend.services.gemini_service import generate_text, is_gemini_configured

        if is_gemini_configured():
            lang_names = {"en": "English", "hi": "Hindi", "kn": "Kannada"}
            return generate_text(
                f"Translate the following text accurately to {lang_names[target_lang]} without adding extra commentary:\n\n{text}",
                temperature=0.1,
            )
    except Exception as exc:
        logger.warning("Gemini translation fallback failed: %s", exc)

    return text
