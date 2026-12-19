"""Google Gemini LLM integration service using official google-genai SDK."""

from __future__ import annotations

import logging
from typing import Any, Optional

from backend.config import Config

logger = logging.getLogger(__name__)

LANGUAGE_LABELS = {
    "en": "English",
    "hi": "Hindi (Devanagari script)",
    "kn": "Kannada (Kannada script)",
}


def is_gemini_configured() -> bool:
    """Return True when a non-empty GEMINI_API_KEY is configured."""
    return bool(Config.GEMINI_API_KEY)


def _get_client():
    if not Config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured in environment variables.")
    from google import genai

    return genai.Client(api_key=Config.GEMINI_API_KEY)


def generate_text(
    prompt: str,
    system_instruction: Optional[str] = None,
    use_pro: bool = False,
    temperature: float = 0.3,
) -> str:
    """Generate a response from Gemini using configurable Flash or Pro model."""
    client = _get_client()
    from google.genai import types

    model_name = Config.GEMINI_PRO_MODEL if use_pro else Config.GEMINI_MODEL
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
    )
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=config,
    )
    return (response.text or "").strip()


def generate_grounded_farmer_response(
    user_message: str,
    language: str,
    agent_outputs: dict[str, Any],
    retrieved_docs: list[dict[str, Any]],
    chat_history: Optional[list[dict[str, str]]] = None,
) -> dict[str, Any]:
    """Synthesize verified agent results and RAG citations into a simple farmer-friendly reply."""
    lang_name = LANGUAGE_LABELS.get(language, "English")

    system_instruction = (
        "You are KrishiAI, a trustworthy agricultural assistant for Indian farmers. "
        f"Respond strictly in {lang_name} using clear, simple, practical language.\n"
        "Use ONLY the requested language and script (for Kannada, start with 'ನಮಸ್ಕಾರ' and use pure Kannada script—never mix Hindi/Devanagari letters).\n"
        "Write in clean plain text with simple numbered or bulleted lines; avoid markdown asterisks (**).\n"
        "Do NOT mention internal software, model, or API names (like EfficientNet, Random Forest, LangGraph, ChromaDB, Whisper, or Open-Meteo) to the farmer.\n"
        "CRITICAL SAFETY RULES:\n"
        "1. Rely ONLY on the verified ML model predictions, real Open-Meteo weather data, and retrieved "
        "official government documents provided in the context for factual claims.\n"
        "2. NEVER invent pesticide names, chemical dosages, application intervals, weather values, "
        "subsidy amounts, eligibility rules, or application deadlines.\n"
        "3. Clearly distinguish verified information (citing the source URL when government data is used) "
        "from general agricultural best-practice suggestions.\n"
        "4. If confidence is low or data is missing, clearly state the uncertainty and recommend consulting "
        "a local Krishi Vigyan Kendra (KVK) or agriculture officer."
    )

    history_block = ""
    if chat_history:
        recent = chat_history[-6:]
        history_block = "\n".join(
            f"{m.get('role', 'user').upper()}: {m.get('content', '')}" for m in recent
        )

    rag_block = ""
    if retrieved_docs:
        rag_block = "\n\n".join(
            f"[Source: {d.get('scheme_name')} | URL: {d.get('source_url')} | Date: {d.get('effective_date')}]\n{d.get('content')}"
            for d in retrieved_docs
        )

    prompt = (
        f"Farmer Question: {user_message}\n\n"
        f"Recent Conversation:\n{history_block or 'None'}\n\n"
        f"Verified Agent Outputs (JSON):\n{agent_outputs}\n\n"
        f"Retrieved Official Government Context:\n{rag_block or 'None'}\n\n"
        "Provide a clear, structured, helpful answer in the requested language."
    )

    if not is_gemini_configured():
        return {
            "text": _deterministic_fallback_response(user_message, language, agent_outputs, retrieved_docs),
            "ai_generated": False,
            "model": None,
            "note": "GEMINI_API_KEY is not configured; returning verified structured agent output.",
        }

    try:
        answer = generate_text(prompt, system_instruction=system_instruction, temperature=0.25)
        return {
            "text": answer,
            "ai_generated": True,
            "model": Config.GEMINI_MODEL,
            "note": None,
        }
    except Exception as exc:
        logger.error("Gemini generation failed: %s", exc)
        return {
            "text": _deterministic_fallback_response(user_message, language, agent_outputs, retrieved_docs),
            "ai_generated": False,
            "model": Config.GEMINI_MODEL,
            "note": f"Gemini API error: {exc}",
        }


def summarize_government_update_multilingual(
    title: str,
    scheme_name: str,
    raw_text: str,
    source_url: str,
) -> dict[str, str]:
    """Generate concise verified summaries in English, Hindi, and Kannada."""
    fallback_en = (
        f"{title} ({scheme_name}). Check full verified details on official portal: {source_url}"
    )
    if not is_gemini_configured():
        from backend.services.translation import translate_text

        return {
            "en": fallback_en,
            "hi": translate_text(fallback_en, "hi", "en"),
            "kn": translate_text(fallback_en, "kn", "en"),
        }

    summaries: dict[str, str] = {}
    for lang_code, lang_label in LANGUAGE_LABELS.items():
        prompt = (
            f"Summarize the following verified official agricultural notice in 2-3 simple sentences in {lang_label}.\n"
            "Do NOT invent any dates, subsidy amounts, or eligibility rules not stated in the notice.\n\n"
            f"Title: {title}\nScheme: {scheme_name}\nSource: {source_url}\nContent:\n{raw_text[:2500]}"
        )
        try:
            summaries[lang_code] = generate_text(prompt, temperature=0.1)
        except Exception:
            summaries[lang_code] = fallback_en
    return summaries


def _deterministic_fallback_response(
    user_message: str,
    language: str,
    agent_outputs: dict[str, Any],
    retrieved_docs: list[dict[str, Any]],
) -> str:
    """Build a factual summary from verified agent outputs when Gemini key is absent."""
    parts: list[str] = []

    if "disease" in agent_outputs and agent_outputs["disease"]:
        d = agent_outputs["disease"]
        parts.append(
            f"Crop Disease Analysis: {d.get('crop', 'Unknown')} — {d.get('disease', 'Unknown')} "
            f"(Confidence: {float(d.get('confidence', 0.0)) * 100:.1f}%)."
        )
        if d.get("warning"):
            parts.append(d["warning"])
        treatment = d.get("treatment") or {}
        if treatment.get("description"):
            parts.append(f"Description: {treatment['description']}")
        if treatment.get("expert_consultation"):
            parts.append(f"Expert Advice: {treatment['expert_consultation']}")

    if "weather" in agent_outputs and agent_outputs["weather"]:
        w = agent_outputs["weather"]
        if w.get("error"):
            parts.append(f"Weather Notice: {w['error']}")
        else:
            cur = w.get("current", {})
            parts.append(
                f"Weather for {w.get('location')}: {cur.get('condition')}, "
                f"Temp {cur.get('temperature_c')} °C, Humidity {cur.get('humidity_pct')}%, "
                f"Wind {cur.get('wind_speed_kmh')} km/h (Retrieved: {w.get('retrieved_at')})."
            )
            adv = w.get("advisories", {})
            if adv.get("irrigation_guidance"):
                parts.append(f"Irrigation: {adv['irrigation_guidance']}")
            if adv.get("spraying_guidance"):
                parts.append(f"Spraying: {adv['spraying_guidance']}")

    if "soil_crop" in agent_outputs and agent_outputs["soil_crop"]:
        sc = agent_outputs["soil_crop"]
        if sc.get("needs_input"):
            parts.append(sc.get("message", "Please provide soil N, P, K, pH, temperature, humidity, and rainfall."))
        else:
            crops = ", ".join(
                f"{c['crop'].title()} ({c['probability']*100:.1f}%)" for c in sc.get("top_crops", [])
            )
            parts.append(f"Indicative Recommended Crops: {crops}. {sc.get('disclaimer', '')}")

    if "government" in agent_outputs and agent_outputs["government"]:
        gov = agent_outputs["government"]
        for item in gov.get("schemes", [])[:2]:
            parts.append(
                f"Official Scheme: {item.get('scheme_name')} — {item.get('summary')} "
                f"Source: {item.get('source_url')}"
            )

    if not parts and retrieved_docs:
        top = retrieved_docs[0]
        parts.append(f"{top.get('content')}\nSource: {top.get('source_url')}")

    if not parts:
        parts.append(
            "Configure GEMINI_API_KEY in .env for full conversational Gemini explanations, or use the "
            "Disease Detection, Weather, Soil & Crop Recommendation, and Government Schemes tools directly."
        )

    combined = "\n\n".join(parts)
    if language in ("hi", "kn"):
        from backend.services.translation import translate_text

        return translate_text(combined, language, "en")
    return combined
