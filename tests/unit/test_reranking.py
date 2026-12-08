"""Tests for rerankers that do not need model weights."""

from __future__ import annotations

from core.reranking import CrossEncoderReranker, NoopReranker


def test_noop_keeps_first_stage_scores() -> None:
    reranker = NoopReranker()

    assert reranker.rerank("q", ["a", "b"], [0.7, 0.4]) == [0.7, 0.4]
    assert not reranker.is_enabled


def test_cross_encoder_is_lazy_and_skips_empty_input() -> None:
    reranker = CrossEncoderReranker("unused-path", batch_size=16)

    assert reranker.rerank("q", [], []) == []
    assert reranker._model is None
    assert reranker.is_enabled
