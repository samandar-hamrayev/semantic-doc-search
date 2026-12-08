"""Process-wide reranker built from settings."""

from __future__ import annotations

from functools import cache

from django.conf import settings

from core.embeddings import resolve_model_path
from core.reranking import CrossEncoderReranker, NoopReranker, Reranker


@cache
def get_reranker() -> Reranker:
    """Return the cross-encoder when RERANK_ENABLED is set, otherwise a no-op."""
    if not settings.RERANK_ENABLED:
        return NoopReranker()
    return CrossEncoderReranker(
        model_path=resolve_model_path(settings.MODELS_DIR, settings.RERANK_MODEL),
        batch_size=settings.EMBED_BATCH_SIZE,
        num_threads=settings.TORCH_NUM_THREADS,
    )
