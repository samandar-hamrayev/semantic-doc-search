"""Candidate merging, ranking, page de-duplication and percent conversion."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class ScoredChunk:
    """A candidate chunk with the single final score used for ordering and display."""

    chunk_id: int
    document_id: int
    page_number: int
    score: float


def merge_candidates(*id_lists: Iterable[int]) -> list[int]:
    """Union candidate id lists, keeping first-seen order and dropping duplicates."""
    return list(dict.fromkeys(chunk_id for ids in id_lists for chunk_id in ids))


def dedupe_by_page(ranked: list[ScoredChunk]) -> list[ScoredChunk]:
    """Keep only the best chunk of each (document, page); input must be sorted best first."""
    seen: set[tuple[int, int]] = set()
    kept: list[ScoredChunk] = []
    for item in ranked:
        key = (item.document_id, item.page_number)
        if key not in seen:
            seen.add(key)
            kept.append(item)
    return kept


def select_results(candidates: list[ScoredChunk], limit: int, dedupe: bool) -> list[ScoredChunk]:
    """Sort by score descending, optionally collapse to one chunk per page, and cut to limit."""
    ranked = sorted(candidates, key=lambda item: item.score, reverse=True)
    if dedupe:
        ranked = dedupe_by_page(ranked)
    return ranked[:limit]


def to_percent(score: float) -> int:
    """Convert a score in [0, 1] to a whole percentage, clamping out-of-range values."""
    return round(min(max(score, 0.0), 1.0) * 100)
