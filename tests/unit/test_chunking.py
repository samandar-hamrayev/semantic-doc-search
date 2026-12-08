"""Tests for page chunking."""

from __future__ import annotations

import pytest

from core.chunking import split_into_chunks


def _words(count: int) -> str:
    return " ".join(f"w{i}" for i in range(count))


def test_short_page_becomes_one_chunk() -> None:
    chunks = split_into_chunks("Qisqa matn.", page_number=3, chunk_words=150, overlap_words=30)

    assert len(chunks) == 1
    assert chunks[0].page_number == 3
    assert chunks[0].chunk_index == 0
    assert chunks[0].word_count == 2


def test_empty_page_yields_no_chunks() -> None:
    assert split_into_chunks("   ", page_number=1, chunk_words=150, overlap_words=30) == []


def test_chunks_respect_size_and_overlap() -> None:
    chunks = split_into_chunks(_words(300), page_number=1, chunk_words=100, overlap_words=20)

    assert all(c.word_count <= 100 for c in chunks)
    first, second = chunks[0].text.split(), chunks[1].text.split()
    assert first[-20:] == second[:20]


def test_chunks_cover_every_word_in_order() -> None:
    chunks = split_into_chunks(_words(250), page_number=1, chunk_words=100, overlap_words=20)

    assert chunks[0].text.split()[0] == "w0"
    assert chunks[-1].text.split()[-1] == "w249"
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_prefers_sentence_boundary_in_second_half_of_window() -> None:
    text = _words(70) + ". " + _words(60)
    chunks = split_into_chunks(text, page_number=1, chunk_words=100, overlap_words=10)

    assert chunks[0].text.endswith("w69.")


def test_rejects_overlap_not_smaller_than_window() -> None:
    with pytest.raises(ValueError):
        split_into_chunks(_words(10), page_number=1, chunk_words=10, overlap_words=10)
