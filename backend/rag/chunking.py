"""Text chunking utilities for RAG documents."""

from __future__ import annotations

from typing import Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.rag.document_loader import SchemeDocument


def chunk_scheme_documents(
    documents: list[SchemeDocument],
    chunk_size: int = 750,
    chunk_overlap: int = 120,
) -> list[dict[str, Any]]:
    """Split official scheme documents into metadata-rich chunks for ChromaDB."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[dict[str, Any]] = []
    for doc in documents:
        text = doc.content or doc.summary
        parts = splitter.split_text(text)
        for idx, part in enumerate(parts):
            chunks.append(
                {
                    "id": f"{doc.scheme_id}__chunk_{idx}",
                    "text": part,
                    "metadata": {
                        "scheme_id": doc.scheme_id,
                        "scheme_name": doc.scheme_name,
                        "department": doc.department,
                        "category": doc.category,
                        "source_url": doc.source_url,
                        "effective_date": doc.effective_date,
                        "chunk_index": idx,
                    },
                }
            )
    return chunks
