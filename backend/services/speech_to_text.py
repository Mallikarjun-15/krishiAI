"""Speech-to-Text service using Whisper + Gemini multilingual audio fallback for Kannada & Hindi."""

from __future__ import annotations

import io
import logging
import re
import tempfile
import wave
from pathlib import Path
from typing import Any, Optional

import av
import numpy as np

from backend.config import Config
from backend.services.gemini_service import is_gemini_configured
from backend.services.translation import detect_language

logger = logging.getLogger(__name__)

_whisper_model = None

KANNADA_CHAR_RE = re.compile(r"[\u0C80-\u0CFF]")
DEVANAGARI_CHAR_RE = re.compile(r"[\u0900-\u097F]")
FOREIGN_SCRIPT_RE = re.compile(r"[\u0600-\u06FF\u0370-\u03FF\u0400-\u04FF\u4E00-\u9FFF]")


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        logger.info("Loading faster-whisper model '%s' on CPU...", Config.WHISPER_MODEL)
        _whisper_model = WhisperModel(Config.WHISPER_MODEL, device="cpu", compute_type="int8")
    return _whisper_model


def _decode_audio_to_16k_mono(audio_path: Path) -> np.ndarray:
    """Decode WAV/WebM/MP3/OGG via PyAV without passing incompatible metadata_errors kwarg."""
    resampler = av.AudioResampler(format="flt", layout="mono", rate=16000)
    chunks: list[np.ndarray] = []

    with av.open(str(audio_path)) as container:
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            raise ValueError("No audio stream found in uploaded recording.")

        for frame in container.decode(audio=0):
            resampled_frames = resampler.resample(frame)
            if resampled_frames is None:
                continue
            if not isinstance(resampled_frames, list):
                resampled_frames = [resampled_frames]
            for rf in resampled_frames:
                arr = rf.to_ndarray()
                chunks.append(arr.reshape(-1).astype(np.float32))

        flushed = resampler.resample(None)
        if flushed is not None:
            if not isinstance(flushed, list):
                flushed = [flushed]
            for rf in flushed:
                arr = rf.to_ndarray()
                chunks.append(arr.reshape(-1).astype(np.float32))

    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks)


def _float32_to_wav_bytes(audio_array: np.ndarray, sample_rate: int = 16000) -> bytes:
    """Convert normalized float32 mono PCM array into standard WAV bytes."""
    clipped = np.clip(audio_array, -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    return buf.getvalue()


def _transcribe_with_gemini(audio_array: np.ndarray, language_hint: Optional[str]) -> Optional[str]:
    """Use Gemini multimodal audio understanding for high-accuracy Kannada, Hindi, or English ASR."""
    if not is_gemini_configured():
        return None

    from google import genai
    from google.genai import types

    lang_prompts = {
        "kn": (
            "The user is an Indian farmer speaking Kannada (ಕನ್ನಡ), possibly mentioning Karnataka districts "
            "(like Dharwad, Kalaburagi, Mandya, Mysuru, Bengaluru), crops, weather/rain (ಮಳೆ), or schemes. "
            "Transcribe the spoken Kannada words verbatim ONLY in Kannada Unicode script (ಕನ್ನಡ ಲಿಪಿ). "
            "Do not translate and do not use Urdu, Arabic, or Greek script. Output ONLY the transcript."
        ),
        "hi": (
            "The user is an Indian farmer speaking Hindi (हिंदी) about crops, weather, soil, or government schemes. "
            "Transcribe the spoken Hindi words verbatim ONLY in Devanagari script. "
            "Do not translate and do not use Urdu/Arabic script. Output ONLY the transcript."
        ),
        "en": (
            "Transcribe the speaker's English speech verbatim (Indian agriculture context). "
            "Output ONLY the transcript with no extra commentary."
        ),
    }
    instruction = lang_prompts.get(
        language_hint or "en",
        "Transcribe the spoken audio verbatim in its original language (Kannada script, Hindi Devanagari, or English). Output ONLY the transcript.",
    )

    wav_bytes = _float32_to_wav_bytes(audio_array)
    client = genai.Client(api_key=Config.GEMINI_API_KEY)
    response = client.models.generate_content(
        model=Config.GEMINI_MODEL,
        contents=[
            types.Part.from_bytes(data=wav_bytes, mime_type="audio/wav"),
            instruction,
        ],
    )
    return (response.text or "").strip() or None


def _script_matches_hint(text: str, language_hint: Optional[str]) -> bool:
    if not text:
        return False
    if FOREIGN_SCRIPT_RE.search(text):
        return False
    if language_hint == "kn":
        return bool(KANNADA_CHAR_RE.search(text))
    if language_hint == "hi":
        return bool(DEVANAGARI_CHAR_RE.search(text))
    return True


def transcribe_audio_file(
    audio_path: Path,
    language_hint: Optional[str] = None,
) -> dict[str, Any]:
    """Transcribe an audio file using Gemini (for Kannada/Hindi accuracy) and Whisper."""
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    audio_array = _decode_audio_to_16k_mono(audio_path)
    duration_sec = round(float(len(audio_array) / 16000.0), 2)
    if audio_array.size == 0:
        return {
            "text": "",
            "whisper_language": language_hint or "en",
            "detected_language": language_hint if language_hint in ("en", "hi", "kn") else "en",
            "language_probability": 0.0,
            "duration_sec": 0.0,
        }

    # For Kannada & Hindi, Gemini multimodal ASR is significantly more accurate than Whisper base.
    # For English or when Gemini is unconfigured, run Whisper and fall back to Gemini if script mismatches.
    transcript = ""
    whisper_lang = language_hint if language_hint in ("en", "hi", "kn") else "en"
    lang_prob = 0.95

    if language_hint in ("kn", "hi") and is_gemini_configured():
        try:
            gemini_text = _transcribe_with_gemini(audio_array, language_hint)
            if gemini_text and _script_matches_hint(gemini_text, language_hint):
                transcript = gemini_text
        except Exception as exc:
            logger.warning("Gemini audio transcription failed, falling back to Whisper: %s", exc)

    if not transcript:
        model = _get_whisper_model()
        lang_arg = language_hint if language_hint in ("en", "hi", "kn") else None
        segments, info = model.transcribe(
            audio_array,
            language=lang_arg,
            beam_size=5,
            vad_filter=False,
        )
        transcript = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
        whisper_lang = getattr(info, "language", None) or whisper_lang
        lang_prob = round(float(getattr(info, "language_probability", 0.0)), 4)

        # If Whisper hallucinated wrong script (e.g., Urdu/Greek for Kannada) and Gemini is available, recover via Gemini
        if (not _script_matches_hint(transcript, language_hint)) and is_gemini_configured():
            try:
                gemini_text = _transcribe_with_gemini(audio_array, language_hint)
                if gemini_text:
                    transcript = gemini_text
            except Exception as exc:
                logger.warning("Gemini fallback transcription failed: %s", exc)

    if language_hint in ("en", "hi", "kn") and _script_matches_hint(transcript, language_hint):
        normalized_lang = language_hint
    elif whisper_lang in ("en", "hi", "kn") and _script_matches_hint(transcript, whisper_lang):
        normalized_lang = whisper_lang
    else:
        normalized_lang = detect_language(transcript, default=language_hint if language_hint in ("en", "hi", "kn") else "en")

    return {
        "text": transcript,
        "whisper_language": whisper_lang,
        "detected_language": normalized_lang,
        "language_probability": lang_prob,
        "duration_sec": duration_sec,
    }


def transcribe_audio_bytes(
    audio_bytes: bytes,
    suffix: str = ".webm",
    language_hint: Optional[str] = None,
) -> dict[str, Any]:
    """Persist uploaded audio bytes to a temp file and transcribe."""
    if not audio_bytes:
        raise ValueError("Uploaded audio payload is empty.")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = Path(tmp.name)

    try:
        return transcribe_audio_file(tmp_path, language_hint=language_hint)
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
