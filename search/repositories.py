"""ORM queries that fetch search candidates from ready documents."""

from __future__ import annotations

from collections import defaultdict

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import F, QuerySet
from pgvector.django import CosineDistance

from core.evidence import SentenceScore
from documents.models import Chunk, DocumentStatus, Sentence


def _ready_chunks() -> QuerySet[Chunk]:
    """Chunks that belong to fully indexed documents."""
    return Chunk.objects.filter(document__status=DocumentStatus.READY)


def vector_candidates(query_vector: list[float], limit: int) -> list[int]:
    """Ids of the chunks nearest to the query vector by cosine distance (HNSW index)."""
    ordered = _ready_chunks().order_by(CosineDistance("embedding", query_vector))
    return list(ordered.values_list("pk", flat=True)[:limit])


def fts_candidates(tsquery: str, limit: int) -> list[int]:
    """Ids of the chunks with the best full-text rank for a raw tsquery."""
    if not tsquery:
        return []
    query = SearchQuery(tsquery, search_type="raw", config="simple")
    ranked = (
        _ready_chunks()
        .filter(search_vector=query)
        .annotate(rank=SearchRank(F("search_vector"), query))
        .order_by("-rank")
    )
    return list(ranked.values_list("pk", flat=True)[:limit])


def with_cosine(chunk_ids: list[int], query_vector: list[float]) -> list[Chunk]:
    """Load candidate chunks with their document and cosine distance to the query."""
    return list(
        Chunk.objects.filter(pk__in=chunk_ids)
        .select_related("document")
        .annotate(distance=CosineDistance("embedding", query_vector))
    )


def sentence_scores(
    chunk_ids: list[int], query_vector: list[float]
) -> dict[int, list[SentenceScore]]:
    """Per chunk, its sentences in order with cosine similarity to the query (one query)."""
    rows = (
        Sentence.objects.filter(chunk_id__in=chunk_ids)
        .annotate(distance=CosineDistance("embedding", query_vector))
        .order_by("chunk_id", "index")
        .values_list("chunk_id", "start", "end", "distance")
    )
    scores: dict[int, list[SentenceScore]] = defaultdict(list)
    for chunk_id, start, end, distance in rows:
        scores[chunk_id].append(SentenceScore(start, end, 1.0 - distance))
    return scores
