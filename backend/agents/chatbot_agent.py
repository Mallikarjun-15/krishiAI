"""KrishiAI Chatbot Agent coordinating conversations via the central LangGraph Orchestrator."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from backend.agents.orchestrator import get_orchestrator
from backend.database.mongo import get_db
from backend.services.text_to_speech import synthesize_speech_file
from backend.utils.serializers import serialize_doc


def run_chatbot_turn(
    message: str = "",
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    preferred_language: Optional[str] = None,
    audio_bytes: Optional[bytes] = None,
    audio_suffix: str = ".webm",
    image_bytes: Optional[bytes] = None,
    image_filename: str = "leaf.jpg",
    soil_params: Optional[dict[str, Any]] = None,
    location: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    include_tts: bool = False,
) -> dict[str, Any]:
    """Execute a full orchestrated turn, persist conversation to MongoDB, and optionally generate TTS."""
    resolved_session = session_id or str(uuid.uuid4())
    db = get_db()

    # Load recent conversation history for follow-up context
    history_docs = list(
        db.chat_history.find({"session_id": resolved_session}).sort("created_at", -1).limit(8)
    )
    history_docs.reverse()
    chat_history = []
    for h in history_docs:
        if h.get("user_message"):
            chat_history.append({"role": "user", "content": h["user_message"]})
        if h.get("assistant_response"):
            chat_history.append({"role": "assistant", "content": h["assistant_response"]})

    input_type = "text"
    if audio_bytes:
        input_type = "voice"
    elif image_bytes:
        input_type = "image"
    elif soil_params:
        input_type = "structured"

    orchestrator = get_orchestrator()
    initial_state = {
        "input_type": input_type,
        "raw_text": message,
        "audio_bytes": audio_bytes,
        "audio_suffix": audio_suffix,
        "image_bytes": image_bytes,
        "image_filename": image_filename,
        "soil_params": soil_params,
        "location": location,
        "latitude": latitude,
        "longitude": longitude,
        "session_id": resolved_session,
        "user_id": user_id,
        "preferred_language": preferred_language,
        "detected_language": preferred_language or "en",
        "chat_history": chat_history,
        "intents": [],
        "agent_outputs": {},
        "retrieved_docs": [],
        "errors": [],
        "aggregated_summary": {},
        "final_response": "",
        "ai_generated": False,
    }

    final_state = orchestrator.invoke(
        initial_state,
        config={"configurable": {"thread_id": resolved_session}},
    )

    detected_lang = final_state.get("detected_language", "en")
    final_text = final_state.get("final_response", "")
    transcript = final_state.get("raw_text", message)
    agent_outputs = final_state.get("agent_outputs", {})
    retrieved_docs = final_state.get("retrieved_docs", [])
    intents = final_state.get("intents", [])

    citations = []
    seen_urls: set[str] = set()
    for d in retrieved_docs:
        url = d.get("source_url")
        if url and url not in seen_urls:
            seen_urls.add(url)
            citations.append(
                {
                    "scheme_name": d.get("scheme_name", "Official Source"),
                    "source_url": url,
                    "effective_date": d.get("effective_date", ""),
                }
            )

    audio_url = None
    if include_tts and final_text:
        tts_path = synthesize_speech_file(final_text, language=detected_lang)
        if tts_path is not None:
            audio_url = f"/api/voice/audio/{tts_path.name}"

    now = datetime.now(timezone.utc)
    record = {
        "session_id": resolved_session,
        "user_id": user_id,
        "input_type": input_type,
        "language": detected_lang,
        "user_message": transcript,
        "assistant_response": final_text,
        "intents": intents,
        "agents_invoked": list(agent_outputs.keys()),
        "citations": citations,
        "ai_generated": bool(final_state.get("ai_generated", False)),
        "audio_url": audio_url,
        "created_at": now,
    }
    res = db.chat_history.insert_one(record)
    record["_id"] = res.inserted_id

    return {
        "id": str(res.inserted_id),
        "session_id": resolved_session,
        "language": detected_lang,
        "transcript": transcript,
        "response": final_text,
        "intents": intents,
        "agent_outputs": agent_outputs,
        "citations": citations,
        "ai_generated": bool(final_state.get("ai_generated", False)),
        "audio_url": audio_url,
        "errors": final_state.get("errors", []),
        "created_at": now.isoformat(),
    }


def get_user_chat_history(user_id: str, session_id: Optional[str] = None, limit: int = 50) -> list[dict[str, Any]]:
    """Fetch persisted chat history for an authenticated user."""
    db = get_db()
    query: dict[str, Any] = {"user_id": user_id}
    if session_id:
        query["session_id"] = session_id
    docs = list(db.chat_history.find(query).sort("created_at", -1).limit(limit))
    docs.reverse()
    return serialize_doc(docs)


def clear_user_chat_history(user_id: str, session_id: Optional[str] = None) -> int:
    """Delete persisted chat history for a user or specific session."""
    db = get_db()
    query: dict[str, Any] = {"user_id": user_id}
    if session_id:
        query["session_id"] = session_id
    res = db.chat_history.delete_many(query)
    return int(res.deleted_count)
