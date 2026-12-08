"""Tests for candidate merging, ranking and percent conversion."""

from __future__ import annotations

import pytest

from core.scoring import ScoredChunk, merge_candidates, select_results, to_percent
from core.textnorm import prefix_tsquery


def _chunk(chunk_id: int, page: int, score: float, document_id: int = 1) -> ScoredChunk:
    return ScoredChunk(chunk_id, document_id, page, score)


def test_merge_keeps_first_seen_order_without_duplicates() -> None:
    assert merge_candidates([3, 1, 2], [2, 5, 3]) == [3, 1, 2, 5]


def test_results_are_strictly_sorted_by_score() -> None:
    picked = select_results([_chunk(1, 1, 0.4), _chunk(2, 2, 0.9), _chunk(3, 3, 0.6)], 10, False)

    assert [c.chunk_id for c in picked] == [2, 3, 1]


def test_dedupe_keeps_best_chunk_per_page_after_sorting() -> None:
    candidates = [_chunk(1, 5, 0.5), _chunk(2, 5, 0.8), _chunk(3, 5, 0.7, document_id=2)]

    picked = select_results(candidates, 10, True)

    assert [c.chunk_id for c in picked] == [2, 3]


def test_limit_is_applied_after_dedupe() -> None:
    candidates = [_chunk(i, page=1 if i < 5 else i, score=1 - i / 100) for i in range(20)]

    picked = select_results(candidates, 10, True)

    assert len(picked) == 10
    assert len({(c.document_id, c.page_number) for c in picked}) == 10


@pytest.mark.parametrize(("score", "percent"), [(0.734, 73), (0.735, 74), (1.2, 100), (-0.1, 0)])
def test_to_percent_rounds_and_clamps(score: float, percent: int) -> None:
    assert to_percent(score) == percent


def test_prefix_tsquery_drops_short_tokens_and_splits_apostrophes() -> None:
    assert prefix_tsquery("Ish haqi o'rtacha va ish", 3) == "ish:* | haqi:* | rtacha:*"


def test_prefix_tsquery_is_empty_without_usable_tokens() -> None:
    assert prefix_tsquery("va u", 3) == ""
