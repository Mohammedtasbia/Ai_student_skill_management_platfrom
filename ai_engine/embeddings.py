"""Sentence Transformers embedding service for semantic skill, career, and resource matching."""

from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer

from ai_engine.config import get_ai_config


class EmbeddingService:
    """Lazy-loading wrapper around SentenceTransformer."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            try:
                self._model = SentenceTransformer(self.model_name, local_files_only=True)
            except Exception:  # noqa: BLE001
                self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_text(self, text: str) -> List[float]:
        vec = self.model.encode(text, normalize_embeddings=True)
        return [float(x) for x in vec.tolist()]

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        vecs = self.model.encode(texts, normalize_embeddings=True)
        return [[float(x) for x in row.tolist()] for row in vecs]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    cfg = get_ai_config()
    return EmbeddingService(cfg.embedding_model_name)
