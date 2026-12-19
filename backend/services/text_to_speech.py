"""Multilingual Text-to-Speech (TTS) service supporting Kannada, Hindi, and English."""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path
from typing import Optional

from backend.config import Config

logger = logging.getLogger(__name__)

SUPPORTED_TTS_LANGUAGES = {"en", "hi", "kn"}
MARKDOWN_CLEAN_RE = re.compile(r"[*_`#>]+")


def synthesize_speech_file(text: str, language: str = "en") -> Optional[Path]:
    """Generate an MP3 speech file using gTTS and return its cached file path."""
    cleaned = MARKDOWN_CLEAN_RE.sub("", (text or "")).strip()
    if not cleaned:
        return None

    lang = language if language in SUPPORTED_TTS_LANGUAGES else Config.TTS_LANGUAGE_FALLBACK
    Config.AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    digest = hashlib.sha256(f"{lang}::{cleaned}".encode("utf-8")).hexdigest()[:24]
    out_path = Config.AUDIO_CACHE_DIR / f"tts_{lang}_{digest}.mp3"

    if out_path.exists() and out_path.stat().st_size > 128:
        return out_path

    try:
        from gtts import gTTS

        tts = gTTS(text=cleaned[:1800], lang=lang, slow=False)
        tts.save(str(out_path))
        return out_path
    except Exception as exc:
        logger.warning("gTTS synthesis failed for lang='%s': %s", lang, exc)
        return None
