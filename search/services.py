"""Search use-case: hybrid candidate retrieval and one final score per result."""

from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings

from core.highlight import highlight, query_terms, snippet
from core.scoring import ScoredChunk, merge_candidates, select_results, to_percent
from core.textnorm import normalize, prefix_tsquery
from documents.embedder import get_embedder
from documents.models import Chunk
from search import repositories
from search.reranker import get_reranker

# Uzbek suffixes attach to the stem, so short tokens would prefix-match almost everything.
MIN_PREFIX_TOKEN_LENGTH = 3


@dataclass(frozen=True)
class SearchResult:
    """One ranked passage shown to the user."""

    document_id: int
    document_title: str
    page_number: int
    text: str
    snippet_html: str
    full_html: str
    score: float
    percent: int


def search(query: str, limit: int | None = None) -> list[SearchResult]:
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
    scored = _final_scores(normalized, list(chunks.values()))
    selected = select_results(scored, limit or settings.RESULTS_LIMIT, settings.DEDUPE_BY_PAGE)
    terms = query_terms(query, MIN_PREFIX_TOKEN_LENGTH)
    return [_to_result(chunks[item.chunk_id], item.score, terms) for item in selected]


def _final_scores(normalized_query: str, chunks: list[Chunk]) -> list[ScoredChunk]:
    """Score candidates with cosine similarity, then let the reranker set the final score."""
    cosines = [1.0 - chunk.distance for chunk in chunks]
    passages = [chunk.text_normalized for chunk in chunks]
    finals = get_reranker().rerank(normalized_query, passages, cosines)
    return [
        ScoredChunk(chunk.pk, chunk.document_id, chunk.page_number, score)
        for chunk, score in zip(chunks, finals, strict=True)
    ]


def _to_result(chunk: Chunk, score: float, terms: list[str]) -> SearchResult:
    """Build the presentation object for one chunk, with highlighted, escaped HTML."""
    return SearchResult(
        document_id=chunk.document_id,
        document_title=chunk.document.title,
        page_number=chunk.page_number,
        text=chunk.text,
        snippet_html=snippet(chunk.text, terms, settings.SNIPPET_CHARS),
        full_html=highlight(chunk.text, terms),
        score=score,
        percent=to_percent(score),
    )
