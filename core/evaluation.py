"""Retrieval metrics over labelled queries: hit@1, recall@k and MRR@k."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Expected:
    """Where the answer to a labelled query lives."""

    document: str
    pages: frozenset[int]


@dataclass(frozen=True)
class QueryOutcome:
    """Rank (1-based) of the first relevant result, or None when it is missing."""

    query: str
    rank: int | None
    seconds: float


@dataclass(frozen=True)
class Summary:
    """Aggregate metrics for a set of queries."""

    queries: int
    hit_at_1: float
    recall_at_k: float
    mrr_at_k: float
    mean_seconds: float


def first_relevant_rank(results: Sequence[tuple[str, int]], expected: Expected) -> int | None:
    """Return the 1-based rank of the first (document, page) result that matches."""
    for rank, (document, page) in enumerate(results, start=1):
        if document == expected.document and page in expected.pages:
            return rank
    return None


def summarize(outcomes: Sequence[QueryOutcome]) -> Summary:
    """Average hit@1, recall@k (any hit) and reciprocal rank over all queries."""
    count = len(outcomes) or 1
    ranks = [outcome.rank for outcome in outcomes]
    return Summary(
        queries=len(outcomes),
        hit_at_1=sum(rank == 1 for rank in ranks) / count,
        recall_at_k=sum(rank is not None for rank in ranks) / count,
        mrr_at_k=sum(1 / rank for rank in ranks if rank) / count,
        mean_seconds=sum(outcome.seconds for outcome in outcomes) / count,
    )
