"""Multilingual Voice Assistant routes (Whisper STT + LangGraph + Gemini + gTTS)."""

from __future__ import annotations

from pathlib import Path
from flask import Blueprint, g, jsonify, request, send_from_directory

from backend.config import Config
from backend.utils.auth import optional_token

voice_bp = Blueprint("voice", __name__, url_prefix="/api/voice")


@voice_bp.post("/transcribe")
def transcribe_audio():
    """Transcribe uploaded audio using Whisper and detect Kannada, Hindi, or English."""
    if "audio" not in request.files:
        return jsonify({"error": "Missing audio file in 'audio' form field."}), 400

    file = request.files["audio"]
    audio_bytes = file.read()
    suffix = Path(file.filename or "recording.webm").suffix or ".webm"
    lang_hint = request.form.get("language")

    try:
        from backend.services.speech_to_text import transcribe_audio_bytes

        stt = transcribe_audio_bytes(audio_bytes, suffix=suffix, language_hint=lang_hint)
        return jsonify(stt)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Speech transcription failed: {exc}"}), 500


@voice_bp.post("/ask")
@optional_token
def voice_ask():
    """End-to-end voice turn: Whisper STT -> LangGraph Agents -> Gemini -> TTS MP3."""
    if "audio" not in request.files:
        return jsonify({"error": "Missing audio file in 'audio' form field."}), 400

    file = request.files["audio"]
    audio_bytes = file.read()
    suffix = Path(file.filename or "recording.webm").suffix or ".webm"
    preferred_lang = request.form.get("language")
    session_id = request.form.get("session_id") or None
    location = request.form.get("location") or None
    user_id = g.current_user["user_id"] if g.current_user else None

    lat = request.form.get("latitude")
    lon = request.form.get("longitude")
    latitude = float(lat) if lat else None
    longitude = float(lon) if lon else None

    try:
        from backend.agents.chatbot_agent import run_chatbot_turn

        result = run_chatbot_turn(
            message="",
            session_id=session_id,
            user_id=user_id,
            preferred_language=preferred_lang if preferred_lang in Config.ALLOWED_LANGUAGES else None,
            audio_bytes=audio_bytes,
            audio_suffix=suffix,
            location=location,
            latitude=latitude,
            longitude=longitude,
            include_tts=True,
        )
        return jsonify(result)
    except Exception as exc:
        return jsonify({"error": f"Voice processing failed: {exc}"}), 500


@voice_bp.post("/tts")
def text_to_speech():
    """Synthesize speech MP3 for a given text and language ('en', 'hi', 'kn')."""
    body = request.get_json(force=True, silent=True) or {}
    text = (body.get("text") or "").strip()
    language = (body.get("language") or "en").strip().lower()
    if not text:
        return jsonify({"error": "Text is required for TTS synthesis."}), 400

    from backend.services.text_to_speech import synthesize_speech_file

    out_path = synthesize_speech_file(text, language=language)
    if out_path is None:
        return jsonify({"error": "TTS synthesis failed or service unavailable."}), 503

    return jsonify({"audio_url": f"/api/voice/audio/{out_path.name}", "language": language})


@voice_bp.get("/audio/<path:filename>")
def serve_tts_audio(filename: str):
    """Serve generated TTS MP3 files safely from audio cache directory."""
    safe_name = Path(filename).name
    if not safe_name.endswith(".mp3"):
        return jsonify({"error": "Invalid audio file."}), 400
    target = Config.AUDIO_CACHE_DIR / safe_name
    if not target.exists():
        return jsonify({"error": "Audio file not found."}), 404
    return send_from_directory(Config.AUDIO_CACHE_DIR, safe_name, mimetype="audio/mpeg")
