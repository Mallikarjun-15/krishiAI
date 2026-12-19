"""Central LangGraph Multi-Agent Orchestrator for KrishiAI."""

from __future__ import annotations

import operator
import re
from typing import Annotated, Any, Optional, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from backend.agents.crop_disease_agent import run_disease_diagnosis
from backend.agents.government_scheme_agent import run_government_scheme_agent
from backend.agents.soil_crop_agent import run_soil_crop_agent
from backend.agents.weather_agent import run_weather_agent
from backend.rag.retrieval import retrieve_scheme_context
from backend.services.gemini_service import generate_grounded_farmer_response
from backend.services.speech_to_text import transcribe_audio_bytes
from backend.services.translation import detect_language


def _merge_dicts(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    merged = dict(left or {})
    merged.update(right or {})
    return merged


class OrchestratorState(TypedDict):
    input_type: str  # "text" | "voice" | "image" | "structured"
    raw_text: str
    audio_bytes: Optional[bytes]
    audio_suffix: str
    image_bytes: Optional[bytes]
    image_filename: str
    soil_params: Optional[dict[str, Any]]
    location: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    session_id: str
    user_id: Optional[str]
    preferred_language: Optional[str]
    detected_language: str
    chat_history: list[dict[str, str]]
    intents: list[str]
    agent_outputs: Annotated[dict[str, Any], _merge_dicts]
    retrieved_docs: Annotated[list[dict[str, Any]], operator.add]
    errors: Annotated[list[str], operator.add]
    aggregated_summary: dict[str, Any]
    final_response: str
    ai_generated: bool


DISEASE_KEYWORDS = (
    "disease", "blight", "rust", "spot", "curl", "virus", "fungus", "leaf", "leaves",
    "yellow", "spots", "pest", "infection", "rot", "mildew",
    "ರೋಗ", "ಎಲೆ", "ಕೀಟ", "ಹಳದಿ", "ಚುಕ್ಕೆ", "ಕೊಳೆ",
    "रोग", "पत्ती", "पत्ते", "बीमारी", "कीट", "पीला",
)
WEATHER_KEYWORDS = (
    "weather", "rain", "rainfall", "forecast", "temperature", "wind", "spray", "irrigate",
    "irrigation", "humidity", "storm", "monsoon",
    "ಮಳೆ", "ಹವಾಮಾನ", "ತಾಪಮಾನ", "ಬಿಸಿಲು", "ಗಾಳಿ", "ಸಿಂಪಡಣೆ", "ಮೋಡ",
    "मौसम", "बारिश", "वर्षा", "सिंचाई", "तापमान", "हवा",
)
SOIL_CROP_KEYWORDS = (
    "soil", "crop", "nitrogen", "phosphorus", "potassium", "npk", "ph", "fertilizer",
    "which crop", "recommend crop", "grow",
    "ಮಣ್ಣು", "ಬೆಳೆ", "ಗೊಬ್ಬರ", "ಸಾರಜನಕ",
    "मिट्टी", "फसल", "खाद", "उर्वरक",
)
GOV_KEYWORDS = (
    "scheme", "yojana", "subsidy", "pm-kisan", "pmkisan", "pmfby", "insurance", "kcc",
    "credit card", "loan", "government", "eligib", "apply", "deadline", "document", "raitamitra",
    "ಯೋಜನೆ", "ಸಬ್ಸಿಡಿ", "ಸರ್ಕಾರ", "ವಿಮೆ", "ಕಿಸಾನ್", "ಅರ್ಜಿ", "ದಾಖಲೆ", "ನೀರಾವರಿ",
    "योजना", "सब्सिडी", "किसान", "बीमा", "सरकार", "आवेदन",
)


def input_processing_node(state: OrchestratorState) -> dict[str, Any]:
    """Normalize incoming text, voice audio, image, or structured soil data."""
    raw_text = (state.get("raw_text") or "").strip()
    audio_bytes = state.get("audio_bytes")
    errors: list[str] = []

    if audio_bytes and not raw_text:
        try:
            stt = transcribe_audio_bytes(
                audio_bytes,
                suffix=state.get("audio_suffix") or ".webm",
                language_hint=state.get("preferred_language"),
            )
            raw_text = stt.get("text", "").strip()
            if not raw_text:
                errors.append(
                    "No speech was detected in the recording. Please speak clearly into your microphone and try again."
                )
            return {
                "raw_text": raw_text,
                "agent_outputs": {"voice_stt": stt},
                "detected_language": stt.get("detected_language", "en"),
                "errors": errors,
            }
        except Exception as exc:
            errors.append(f"Voice transcription error: {exc}")

    return {"raw_text": raw_text, "errors": errors}


def language_detection_node(state: OrchestratorState) -> dict[str, Any]:
    """Determine farmer language ('en', 'hi', 'kn') from input text or user preference."""
    preferred = state.get("preferred_language")
    if preferred in ("en", "hi", "kn"):
        return {"detected_language": preferred}

    already_detected = state.get("detected_language")
    if already_detected in ("en", "hi", "kn") and state.get("audio_bytes"):
        return {"detected_language": already_detected}

    detected = detect_language(state.get("raw_text", ""), default="en")
    return {"detected_language": detected}


KARNATAKA_CITIES_KN = {
    "ಧಾರವಾಡ": "Dharwad",
    "ಕಲಬುರಗಿ": "Kalaburagi",
    "ಗುಲ್ಬರ್ಗಾ": "Kalaburagi",
    "ಬೆಂಗಳೂರು": "Bengaluru",
    "ಮೈಸೂರು": "Mysuru",
    "ಮಂಡ್ಯ": "Mandya",
    "ಹುಬ್ಬಳ್ಳಿ": "Hubballi",
    "ಬೆಳಗಾವಿ": "Belagavi",
    "ಶಿವಮೊಗ್ಗ": "Shivamogga",
    "ದಾವಣಗೆರೆ": "Davanagere",
    "ಬಳ್ಳಾರಿ": "Ballari",
    "ತುಮಕೂರು": "Tumakuru",
    "ರಾಯಚೂರು": "Raichur",
    "ಬೀದರ್": "Bidar",
    "ವಿಜಯಪುರ": "Vijayapura",
    "ಉಡುಪಿ": "Udupi",
    "ಮಂಗಳೂರು": "Mangaluru",
    "ಹಾಸನ": "Hassan",
    "ಕೊಪ್ಪಳ": "Koppal",
    "ಗದಗ": "Gadag",
    "ಹಾವೇರಿ": "Haveri",
    "ಚಿತ್ರದುರ್ಗ": "Chitradurga",
    "ಕೋಲಾರ": "Kolar",
}


def _extract_location_from_text(text: str) -> Optional[str]:
    for kn_name, en_name in KARNATAKA_CITIES_KN.items():
        if kn_name in text:
            return en_name
    match = re.search(r"\b(?:in|at|for|near)\s+([A-Za-z][A-Za-z\s]{2,35})", text, re.IGNORECASE)
    if match:
        candidate = match.group(1).strip(" ?.,!")
        stop_words = {"my farm", "my field", "tomorrow", "today", "karnataka", "this week"}
        if candidate.lower() not in stop_words:
            return candidate
    return None


def intent_classification_node(state: OrchestratorState) -> dict[str, Any]:
    """Classify farmer intent into one or more specialized agents or general agri chat."""
    text = (state.get("raw_text") or "").lower()
    intents: list[str] = []

    has_image = bool(state.get("image_bytes"))
    has_soil = bool(state.get("soil_params"))
    has_coords = state.get("latitude") is not None and state.get("longitude") is not None

    if has_image or any(kw in text for kw in DISEASE_KEYWORDS):
        intents.append("disease")
    if has_coords or any(kw in text for kw in WEATHER_KEYWORDS):
        intents.append("weather")
    if has_soil or any(kw in text for kw in SOIL_CROP_KEYWORDS):
        intents.append("soil_crop")
    if any(kw in text for kw in GOV_KEYWORDS):
        intents.append("government")

    if not intents:
        intents.append("general_agri")

    spoken_loc = _extract_location_from_text(state.get("raw_text") or "")
    updates: dict[str, Any] = {"intents": intents}
    if spoken_loc:
        updates["location"] = spoken_loc
    return updates


def route_to_agents(state: OrchestratorState) -> list[str]:
    """Conditional routing supporting parallel execution of independent agent nodes."""
    if state.get("errors") and not state.get("raw_text") and not state.get("image_bytes"):
        return ["error_handling"]

    intents = state.get("intents") or ["general_agri"]
    node_map = {
        "disease": "disease_agent",
        "weather": "weather_agent",
        "soil_crop": "soil_crop_agent",
        "government": "government_agent",
    }
    targets = [node_map[i] for i in intents if i in node_map]
    return targets or ["result_aggregation"]


def disease_agent_node(state: OrchestratorState) -> dict[str, Any]:
    """Execute Crop Disease Detection Agent or prompt farmer for a leaf image."""
    image_bytes = state.get("image_bytes")
    lang = state.get("detected_language", "en")

    if not image_bytes:
        return {
            "agent_outputs": {
                "disease": {
                    "needs_image": True,
                    "message": (
                        "Please upload or capture a clear close-up photo of the affected plant leaf "
                        "so our EfficientNetB0 disease detector can diagnose it accurately."
                    ),
                }
            }
        }

    try:
        res = run_disease_diagnosis(
            image_bytes=image_bytes,
            filename=state.get("image_filename") or "leaf.jpg",
            language=lang,
        )
        return {"agent_outputs": {"disease": res}}
    except Exception as exc:
        return {"errors": [f"Disease agent error: {exc}"]}


def weather_agent_node(state: OrchestratorState) -> dict[str, Any]:
    """Execute Weather Intelligence Agent via Open-Meteo."""
    lang = state.get("detected_language", "en")
    loc = state.get("location")
    lat = state.get("latitude")
    lon = state.get("longitude")

    if not loc and (lat is None or lon is None):
        return {
            "agent_outputs": {
                "weather": {
                    "needs_location": True,
                    "error": (
                        "Please share your village, city, district name, or GPS location so I can fetch "
                        "real-time Open-Meteo weather and spraying/irrigation advice."
                    ),
                }
            }
        }

    res = run_weather_agent(
        location=loc,
        latitude=lat,
        longitude=lon,
        language=lang,
        include_explanation=False,
    )
    return {"agent_outputs": {"weather": res}}


def soil_crop_agent_node(state: OrchestratorState) -> dict[str, Any]:
    """Execute Soil & Crop Recommendation Agent or request N, P, K, pH, rainfall inputs."""
    soil_params = state.get("soil_params")
    lang = state.get("detected_language", "en")

    if not soil_params:
        return {
            "agent_outputs": {
                "soil_crop": {
                    "needs_input": True,
                    "message": (
                        "To recommend suitable crops using our Random Forest model, please enter or provide "
                        "soil N, P, K, pH, temperature (°C), humidity (%), and rainfall (mm)."
                    ),
                }
            }
        }

    try:
        res = run_soil_crop_agent(soil_params, language=lang)
        return {"agent_outputs": {"soil_crop": res}}
    except Exception as exc:
        return {"errors": [f"Soil & crop agent error: {exc}"]}


def government_agent_node(state: OrchestratorState) -> dict[str, Any]:
    """Execute Government Schemes RAG Agent."""
    query = state.get("raw_text") or "government agricultural schemes for farmers"
    lang = state.get("detected_language", "en")
    try:
        res = run_government_scheme_agent(query=query, language=lang, include_explanation=False)
        retrieved = res.pop("retrieved_docs", [])
        return {
            "agent_outputs": {"government": res},
            "retrieved_docs": retrieved,
        }
    except Exception as exc:
        return {"errors": [f"Government scheme agent error: {exc}"]}


def result_aggregation_node(state: OrchestratorState) -> dict[str, Any]:
    """Validate and aggregate structured outputs from all invoked agents."""
    outputs = state.get("agent_outputs") or {}
    intents = state.get("intents") or []
    retrieved = list(state.get("retrieved_docs") or [])

    # For general agriculture questions, enrich with verified ChromaDB knowledge if helpful
    if "general_agri" in intents and not retrieved and state.get("raw_text"):
        try:
            retrieved = retrieve_scheme_context(state["raw_text"], top_k=2)
        except Exception:
            retrieved = []

    return {
        "aggregated_summary": {
            "intents": intents,
            "agents_invoked": [k for k in outputs.keys() if k != "voice_stt"],
            "has_errors": bool(state.get("errors")),
        },
        "retrieved_docs": retrieved,
    }


def response_generation_node(state: OrchestratorState) -> dict[str, Any]:
    """Synthesize final multilingual response via Gemini grounded in verified outputs."""
    lang = state.get("detected_language", "en")
    outputs = state.get("agent_outputs") or {}
    retrieved = state.get("retrieved_docs") or []

    generated = generate_grounded_farmer_response(
        user_message=state.get("raw_text") or "Assist the farmer based on provided inputs.",
        language=lang,
        agent_outputs=outputs,
        retrieved_docs=retrieved,
        chat_history=state.get("chat_history") or [],
    )
    return {
        "final_response": generated["text"],
        "ai_generated": bool(generated["ai_generated"]),
    }


def error_handling_node(state: OrchestratorState) -> dict[str, Any]:
    """Handle unrecoverable input errors gracefully without fabricating answers."""
    errors = state.get("errors") or ["Unable to process request."]
    return {
        "final_response": " ".join(errors),
        "ai_generated": False,
    }


def build_krishiai_graph():
    """Compile the central KrishiAI LangGraph StateGraph with MemorySaver checkpointing."""
    graph = StateGraph(OrchestratorState)

    graph.add_node("input_processing", input_processing_node)
    graph.add_node("language_detection", language_detection_node)
    graph.add_node("intent_classification", intent_classification_node)
    graph.add_node("disease_agent", disease_agent_node)
    graph.add_node("weather_agent", weather_agent_node)
    graph.add_node("soil_crop_agent", soil_crop_agent_node)
    graph.add_node("government_agent", government_agent_node)
    graph.add_node("result_aggregation", result_aggregation_node)
    graph.add_node("response_generation", response_generation_node)
    graph.add_node("error_handling", error_handling_node)

    graph.add_edge(START, "input_processing")
    graph.add_edge("input_processing", "language_detection")
    graph.add_edge("language_detection", "intent_classification")

    graph.add_conditional_edges(
        "intent_classification",
        route_to_agents,
        [
            "disease_agent",
            "weather_agent",
            "soil_crop_agent",
            "government_agent",
            "result_aggregation",
            "error_handling",
        ],
    )

    graph.add_edge("disease_agent", "result_aggregation")
    graph.add_edge("weather_agent", "result_aggregation")
    graph.add_edge("soil_crop_agent", "result_aggregation")
    graph.add_edge("government_agent", "result_aggregation")

    graph.add_edge("result_aggregation", "response_generation")
    graph.add_edge("response_generation", END)
    graph.add_edge("error_handling", END)

    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


_compiled_graph = None


def get_orchestrator():
    """Return singleton compiled LangGraph orchestrator."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_krishiai_graph()
    return _compiled_graph
