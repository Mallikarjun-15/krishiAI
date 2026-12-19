"""Embedding provider for ChromaDB RAG (Gemini embeddings or multilingual Sentence Transformers)."""

from __future__ import annotations

import hashlib
import logging
import math
from typing import Optional

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from backend.config import Config

logger = logging.getLogger(__name__)


class KrishiEmbeddingFunction(EmbeddingFunction[Documents]):
    """ChromaDB-compatible embedding function with Gemini, SentenceTransformer, and offline fallback."""

    @staticmethod
    def name() -> str:
        return "krishiai_multilingual_embedding"

    def get_config(self) -> dict:
        return {"backend": self._backend}

    @classmethod
    def build_from_config(cls, config: dict) -> "KrishiEmbeddingFunction":
        return cls()

    def __init__(self) -> None:
        self._st_model = None
        self._gemini_client = None
        self._backend = self._detect_backend()

    def _detect_backend(self) -> str:
        if Config.GEMINI_API_KEY:
            try:
                from google import genai

                self._gemini_client = genai.Client(api_key=Config.GEMINI_API_KEY)
                return "gemini"
            except Exception as exc:
                logger.warning("Gemini embedding init failed, trying SentenceTransformers: %s", exc)

        try:
            from sentence_transformers import SentenceTransformer

            local_cache = Config.MODELS_DIR / "embeddings_cache" / Config.LOCAL_EMBEDDING_MODEL.replace("/", "_")
            if local_cache.exists():
                self._st_model = SentenceTransformer(str(local_cache), local_files_only=True)
                return "sentence_transformers"

            self._st_model = SentenceTransformer(
                Config.LOCAL_EMBEDDING_MODEL,
                local_files_only=True,
            )
            return "sentence_transformers"
        except Exception as exc:
            logger.warning(
                "Local SentenceTransformer model not cached (%s); using deterministic local hash embeddings.",
                exc,
            )
            return "hash_fallback"

    def __call__(self, input: Documents) -> Embeddings:
        texts = list(input)
        if not texts:
            return []

        if self._backend == "gemini" and self._gemini_client is not None:
            try:
                response = self._gemini_client.models.embed_content(
                    model=Config.GEMINI_EMBEDDING_MODEL,
                    contents=texts,
                )
                return [list(emb.values) for emb in response.embeddings]
            except Exception as exc:
                logger.warning("Gemini embedding call failed (%s), falling back locally.", exc)

        if self._st_model is not None:
            vectors = self._st_model.encode(texts, normalize_embeddings=True)
            return [vec.tolist() for vec in vectors]

        # Deterministic normalized n-gram hash projection (384-dim) for offline test safety
        return [self._hash_embed(t) for t in texts]

    @staticmethod
    def _hash_embed(text: str, dim: int = 384) -> list[float]:
        vec = [0.0] * dim
        tokens = [tok.strip(".,!?:;()[]{}\"'").lower() for tok in text.split()]
        for tok in tokens:
            if not tok:
                continue
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


_embedding_instance: Optional[KrishiEmbeddingFunction] = None


def get_embedding_function() -> KrishiEmbeddingFunction:
    """Return singleton embedding function instance."""
    global _embedding_instance
    if _embedding_instance is None:
        _embedding_instance = KrishiEmbeddingFunction()
    return _embedding_instance
