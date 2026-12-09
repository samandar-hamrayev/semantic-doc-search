"""Search use-case: hybrid candidate retrieval and one final score per result."""

from __future__ import annotations

from dataclasses import dataclass, replace

from django.conf import settings

from core.evidence import Excerpt, SentenceScore, excerpt, pick_evidence, whole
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
    snippet: Excerpt
    full: Excerpt
    evidence: str
    score: float
    percent: int
    band: str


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
    scored = _final_scores(normalized, chunks)
    selected = select_results(scored, limit or settings.RESULTS_LIMIT, settings.DEDUPE_BY_PAGE)
    # Sentence vectors only choose what to highlight; order and percent stay the chunk score.
    sentences = repositories.sentence_scores([item.chunk_id for item in selected], query_vector)
    return [
        _to_result(chunks[item.chunk_id], item.score, sentences.get(item.chunk_id, []))
        for item in selected
    ]


def _final_scores(normalized_query: str, chunks: dict[int, Chunk]) -> list[ScoredChunk]:
    """Score candidates by cosine similarity; if reranking, rescore the best of them."""
    scored = [
        ScoredChunk(chunk.pk, chunk.document_id, chunk.page_number, 1.0 - chunk.distance)
        for chunk in chunks.values()
    ]
    reranker = get_reranker()
    if not reranker.is_enabled:
        return scored
    # Each passage costs a full cross-encoder pass on CPU, so only a cosine shortlist is reranked;
    # the rest are dropped so that every result is scored on the same scale.
    shortlist = select_results(scored, settings.RERANK_CANDIDATES, dedupe=False)
    passages = [chunks[item.chunk_id].text_normalized for item in shortlist]
    finals = reranker.rerank(normalized_query, passages, [item.score for item in shortlist])
    return [replace(item, score=final) for item, final in zip(shortlist, finals, strict=True)]


def _to_result(chunk: Chunk, score: float, sentences: list[SentenceScore]) -> SearchResult:
    """Build the presentation object for one chunk around its most relevant sentence."""
    evidence = pick_evidence(sentences, settings.EVIDENCE_DELTA)
    percent = to_percent(score)
    return SearchResult(
        document_id=chunk.document_id,
        document_title=chunk.document.title,
        page_number=chunk.page_number,
        text=chunk.text,
        snippet=excerpt(chunk.text, evidence, settings.SNIPPET_CHARS),
        full=whole(chunk.text, evidence),
        evidence=chunk.text[evidence.start : evidence.end] if evidence else "",
        score=score,
        percent=percent,
        band=_band(percent),
    )


def _band(percent: int) -> str:
    """Colour band of a percentage: high, mid or low."""
    if percent >= settings.SCORE_HIGH_PERCENT:
        return "high"
    if percent >= settings.SCORE_MID_PERCENT:
        return "mid"
    return "low"
