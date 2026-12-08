"""Search use-case: hybrid candidate retrieval and one final score per result."""

from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings

from core.scoring import ScoredChunk, merge_candidates, select_results, to_percent
from core.textnorm import normalize, prefix_tsquery
from documents.embedder import get_embedder
from documents.models import Chunk
from search import repositories

# Uzbek suffixes attach to the stem, so short tokens would prefix-match almost everything.
MIN_PREFIX_TOKEN_LENGTH = 3


@dataclass(frozen=True)
class SearchResult:
    """One ranked passage shown to the user."""

    document_id: int
    document_title: str
    page_number: int
    text: str
    score: float
    percent: int


def search(query: str) -> list[SearchResult]:
    """Return the best passages for a free-text query, sorted by the displayed percentage."""
    normalized = normalize(query)
    if not normalized:
        return []
    query_vector = get_embedder().embed_query(normalized)
    candidate_ids = merge_candidates(
        repositories.vector_candidates(query_vector, settings.VECTOR_CANDIDATES),
        repositories.fts_candidates(
            prefix_tsquery(normalized, MIN_PREFIX_TOKEN_LENGTH), settings.FTS_CANDIDATES
        ),
    )
    chunks = {chunk.pk: chunk for chunk in repositories.with_cosine(candidate_ids, query_vector)}
    scored = [
        ScoredChunk(chunk.pk, chunk.document_id, chunk.page_number, 1.0 - chunk.distance)
        for chunk in chunks.values()
    ]
    selected = select_results(scored, settings.RESULTS_LIMIT, settings.DEDUPE_BY_PAGE)
    return [_to_result(chunks[item.chunk_id], item.score) for item in selected]


def _to_result(chunk: Chunk, score: float) -> SearchResult:
    """Build the presentation object for one chunk."""
    return SearchResult(
        document_id=chunk.document_id,
        document_title=chunk.document.title,
        page_number=chunk.page_number,
        text=chunk.text,
        score=score,
        percent=to_percent(score),
    )
