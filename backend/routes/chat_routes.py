"""KrishiAI Gemini AI Chatbot & LangGraph Orchestrator routes."""

from __future__ import annotations

import json
from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from backend.config import Config
from backend.database.schemas import ChatRequest, SoilRecommendationRequest
from backend.utils.auth import optional_token, token_required

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")


@chat_bp.post("")
@optional_token
def chat_message():
    """Process a farmer chat turn (text, optional leaf image, soil params, or location) via LangGraph."""
    user_id = g.current_user["user_id"] if g.current_user else None

    if request.content_type and "multipart/form-data" in request.content_type:
        message = (request.form.get("message") or "").strip()
        session_id = request.form.get("session_id") or None
        language = request.form.get("language") or None
        location = request.form.get("location") or None
        include_tts = request.form.get("include_tts", "false").lower() == "true"

        lat = request.form.get("latitude")
        lon = request.form.get("longitude")
        latitude = float(lat) if lat else None
        longitude = float(lon) if lon else None

        soil_params = None
        soil_raw = request.form.get("soil_params")
        if soil_raw:
            try:
                soil_params = SoilRecommendationRequest.model_validate(json.loads(soil_raw)).model_dump()
            except Exception as exc:
                return jsonify({"error": f"Invalid soil_params JSON: {exc}"}), 400

        image_bytes = None
        image_filename = "leaf.jpg"
        if "image" in request.files and request.files["image"].filename:
            img_file = request.files["image"]
            image_bytes = img_file.read()
            image_filename = img_file.filename

        if not message and not image_bytes:
            return jsonify({"error": "Provide a message or attach a crop leaf image."}), 400

        from backend.agents.chatbot_agent import run_chatbot_turn

        result = run_chatbot_turn(
            message=message or "Please diagnose this leaf image and explain the treatment.",
            session_id=session_id,
            user_id=user_id,
            preferred_language=language if language in Config.ALLOWED_LANGUAGES else None,
            image_bytes=image_bytes,
            image_filename=image_filename,
            soil_params=soil_params,
            location=location,
            latitude=latitude,
            longitude=longitude,
            include_tts=include_tts,
        )
        return jsonify(result)

    try:
        raw_body = request.get_json(force=True, silent=True) or {}
        payload = ChatRequest.model_validate(raw_body)
    except ValidationError as exc:
        return jsonify({"error": "Validation error", "details": exc.errors()}), 400

    include_tts = bool(raw_body.get("include_tts", False))
    from backend.agents.chatbot_agent import run_chatbot_turn

    result = run_chatbot_turn(
        message=payload.message,
        session_id=payload.session_id,
        user_id=user_id,
        preferred_language=payload.language,
        soil_params=payload.soil_params.model_dump() if payload.soil_params else None,
        location=payload.location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        include_tts=include_tts,
    )
    return jsonify(result)


@chat_bp.get("/history")
@token_required
def get_history():
    """Return saved chat history for the authenticated farmer."""
    from backend.agents.chatbot_agent import get_user_chat_history

    session_id = request.args.get("session_id")
    limit = min(int(request.args.get("limit", "60")), 200)
    items = get_user_chat_history(g.current_user["user_id"], session_id=session_id, limit=limit)
    return jsonify({"history": items})


@chat_bp.delete("/history")
@token_required
def delete_history():
    """Clear chat history for the authenticated farmer (optionally scoped to session_id)."""
    from backend.agents.chatbot_agent import clear_user_chat_history

    session_id = request.args.get("session_id")
    deleted = clear_user_chat_history(g.current_user["user_id"], session_id=session_id)
    return jsonify({"message": "Chat history cleared.", "deleted_count": deleted})
