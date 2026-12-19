"""RAG retrieval helpers for verified government agricultural scheme queries."""

from __future__ import annotations

from typing import Any, Optional

from backend.rag.vector_store import ensure_vector_store_populated, get_schemes_collection


def retrieve_scheme_context(
    query: str,
    top_k: int = 4,
    persist_dir: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Retrieve relevant official government scheme chunks with citations from ChromaDB."""
    ensure_vector_store_populated(persist_dir=persist_dir)
    collection = get_schemes_collection(persist_dir=persist_dir)

    results = collection.query(
        query_texts=[query],
        n_results=min(top_k, max(collection.count(), 1)),
        include=["documents", "metadatas", "distances"],
    )

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    dists = (results.get("distances") or [[]])[0]

    retrieved: list[dict[str, Any]] = []
    for text, meta, dist in zip(docs, metas, dists):
        similarity = round(max(0.0, 1.0 - float(dist)), 4)
        retrieved.append(
            {
                "content": text,
                "scheme_id": meta.get("scheme_id", ""),
                "scheme_name": meta.get("scheme_name", ""),
                "department": meta.get("department", ""),
                "category": meta.get("category", ""),
                "source_url": meta.get("source_url", ""),
                "effective_date": meta.get("effective_date", ""),
                "similarity": similarity,
            }
        )
    return retrieved
