"""Tests for retrieval metrics."""

from __future__ import annotations

import pytest

from core.evaluation import Expected, QueryOutcome, first_relevant_rank, summarize

EXPECTED = Expected("kodeks.pdf", frozenset({4, 5}))


def test_first_relevant_rank_matches_document_and_page() -> None:
    results = [("kodeks.pdf", 1), ("boshqa.pdf", 4), ("kodeks.pdf", 5)]

    assert first_relevant_rank(results, EXPECTED) == 3


def test_first_relevant_rank_is_none_when_missing() -> None:
    assert first_relevant_rank([("kodeks.pdf", 9)], EXPECTED) is None


def test_summarize_computes_hit_recall_and_mrr() -> None:
    outcomes = [QueryOutcome("a", 1, 0.2), QueryOutcome("b", 4, 0.4), QueryOutcome("c", None, 0.6)]

    summary = summarize(outcomes)

    assert summary.hit_at_1 == pytest.approx(1 / 3)
    assert summary.recall_at_k == pytest.approx(2 / 3)
    assert summary.mrr_at_k == pytest.approx((1 + 0.25) / 3)
    assert summary.mean_seconds == pytest.approx(0.4)
