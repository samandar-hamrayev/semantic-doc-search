"""Process-wide embedder built from settings."""

from __future__ import annotations

from functools import cache

from django.conf import settings

from core.embeddings import Embedder, HashEmbedder, SentenceTransformerEmbedder, resolve_model_path


@cache
def get_embedder() -> Embedder:
    """Return the single embedder of this process, chosen by EMBEDDER_BACKEND."""
    if settings.EMBEDDER_BACKEND == "fake":
        return HashEmbedder(settings.EMBEDDING_DIM)
    return SentenceTransformerEmbedder(
        model_id=settings.EMBEDDING_MODEL,
        model_path=resolve_model_path(settings.MODELS_DIR, settings.EMBEDDING_MODEL),
        dimension=settings.EMBEDDING_DIM,
        batch_size=settings.EMBED_BATCH_SIZE,
        num_threads=settings.TORCH_NUM_THREADS,
        query_prefix=settings.EMBEDDING_QUERY_PREFIX,
        passage_prefix=settings.EMBEDDING_PASSAGE_PREFIX,
    )
