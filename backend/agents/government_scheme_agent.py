"""Agent 4: Government Agricultural Schemes & Daily Updates RAG Agent."""

from __future__ import annotations

from typing import Any

from backend.rag.document_loader import VERIFIED_OFFICIAL_SCHEMES
from backend.rag.retrieval import retrieve_scheme_context
from backend.services.gemini_service import generate_grounded_farmer_response


def run_government_scheme_agent(
    query: str,
    language: str = "en",
    include_explanation: bool = True,
) -> dict[str, Any]:
    """Retrieve verified official government scheme info from ChromaDB and answer via Gemini."""
    retrieved = retrieve_scheme_context(query, top_k=4)

    # Match retrieved scheme_ids to full structured verified scheme records
    by_id = {s.scheme_id: s for s in VERIFIED_OFFICIAL_SCHEMES}
    matched_schemes: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for doc in retrieved:
        sid = doc.get("scheme_id", "")
        if sid in seen_ids:
            continue
        seen_ids.add(sid)
        if sid in by_id:
            s = by_id[sid]
            matched_schemes.append(
                {
                    "scheme_id": s.scheme_id,
                    "scheme_name": s.scheme_name,
                    "department": s.department,
                    "category": s.category,
                    "summary": s.summary,
                    "eligibility": s.eligibility,
                    "benefits": s.benefits,
                    "application_procedure": s.application_procedure,
                    "required_documents": s.required_documents,
                    "deadline_info": s.deadline_info,
                    "source_url": s.source_url,
                    "effective_date": s.effective_date,
                    "similarity": doc.get("similarity", 0.0),
                }
            )
        else:
            matched_schemes.append(
                {
                    "scheme_id": sid,
                    "scheme_name": doc.get("scheme_name", "Official Agricultural Update"),
                    "department": doc.get("department", "Official Government Portal"),
                    "category": doc.get("category", "Update"),
                    "summary": doc.get("content", ""),
                    "eligibility": "Refer to official notice URL.",
                    "benefits": "Refer to official notice URL.",
                    "application_procedure": "Visit the official source link provided.",
                    "required_documents": [],
                    "deadline_info": "See official portal announcement.",
                    "source_url": doc.get("source_url", ""),
                    "effective_date": doc.get("effective_date", ""),
                    "similarity": doc.get("similarity", 0.0),
                }
            )

    agent_payload = {
        "schemes": matched_schemes,
        "citations": [
            {
                "scheme_name": m["scheme_name"],
                "source_url": m["source_url"],
                "effective_date": m["effective_date"],
            }
            for m in matched_schemes
        ],
    }

    answer_text = ""
    ai_generated = False
    if include_explanation:
        explanation = generate_grounded_farmer_response(
            user_message=(
                f"Answer the farmer's government scheme question strictly using retrieved official details, "
                f"including scheme name, eligibility, benefits, application steps, documents, official URL, and date: {query}"
            ),
            language=language,
            agent_outputs={"government": agent_payload},
            retrieved_docs=retrieved,
        )
        answer_text = explanation["text"]
        ai_generated = explanation["ai_generated"]

    return {
        **agent_payload,
        "retrieved_docs": retrieved,
        "answer": answer_text,
        "ai_generated": ai_generated,
    }
