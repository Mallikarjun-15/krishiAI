"""ChromaDB persistent vector store for official agricultural schemes and updates."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import chromadb

from backend.config import Config
from backend.rag.chunking import chunk_scheme_documents
from backend.rag.document_loader import SchemeDocument, get_seed_scheme_documents
from backend.rag.embeddings import get_embedding_function

logger = logging.getLogger(__name__)

SCHEMES_COLLECTION = "krishiai_gov_schemes"

_chroma_client: Optional[chromadb.PersistentClient] = None


def get_chroma_client(persist_dir: Optional[str] = None) -> chromadb.PersistentClient:
    """Get or create persistent ChromaDB client."""
    global _chroma_client
    target = persist_dir or Config.CHROMA_PERSIST_DIR
    Path(target).mkdir(parents=True, exist_ok=True)
    if _chroma_client is None or persist_dir is not None:
        _chroma_client = chromadb.PersistentClient(path=target)
    return _chroma_client


def get_schemes_collection(persist_dir: Optional[str] = None):
    """Return the ChromaDB collection for official government schemes."""
    client = get_chroma_client(persist_dir)
    emb_fn = get_embedding_function()
    collection_name = f"{SCHEMES_COLLECTION}_{emb_fn._backend}"
    return client.get_or_create_collection(
        name=collection_name,
        embedding_function=emb_fn,
        metadata={"hnsw:space": "cosine"},
    )


def index_scheme_documents(
    documents: Optional[list[SchemeDocument]] = None,
    persist_dir: Optional[str] = None,
) -> int:
    """Chunk and upsert official scheme documents into ChromaDB."""
    docs = documents if documents is not None else get_seed_scheme_documents()
    chunks = chunk_scheme_documents(docs)
    if not chunks:
        return 0

    collection = get_schemes_collection(persist_dir)
    collection.upsert(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
    )
    logger.info("Indexed %d scheme chunks into ChromaDB (%s).", len(chunks), SCHEMES_COLLECTION)
    return len(chunks)


def index_dynamic_update(
    update_id: str,
    title: str,
    scheme_name: str,
    department: str,
    category: str,
    source_url: str,
    published_date: str,
    summary_text: str,
    persist_dir: Optional[str] = None,
) -> None:
    """Index a newly detected official government notification into ChromaDB."""
    collection = get_schemes_collection(persist_dir)
    doc_text = (
        f"Official Update Title: {title}\n"
        f"Scheme Name: {scheme_name}\n"
        f"Department: {department}\n"
        f"Category: {category}\n"
        f"Published Date: {published_date}\n"
        f"Official Source URL: {source_url}\n"
        f"Summary: {summary_text}"
    )
    collection.upsert(
        ids=[f"update__{update_id}"],
        documents=[doc_text],
        metadatas=[
            {
                "scheme_id": f"update_{update_id}",
                "scheme_name": scheme_name,
                "department": department,
                "category": category,
                "source_url": source_url,
                "effective_date": published_date,
                "chunk_index": 0,
            }
        ],
    )


def ensure_vector_store_populated(persist_dir: Optional[str] = None) -> int:
    """Ensure ChromaDB contains the official scheme baseline."""
    collection = get_schemes_collection(persist_dir)
    if collection.count() == 0:
        return index_scheme_documents(persist_dir=persist_dir)
    return collection.count()
