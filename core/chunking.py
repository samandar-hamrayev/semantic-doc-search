"""Sentence-aware word-window chunking within a single page."""

from __future__ import annotations

from dataclasses import dataclass

SENTENCE_ENDINGS = (".", "!", "?", "…")


@dataclass(frozen=True)
class Chunk:
    """A passage of one page, ready to be normalized and embedded."""

    page_number: int
    chunk_index: int
    text: str
    word_count: int


def split_into_chunks(
    text: str, page_number: int, chunk_words: int, overlap_words: int
) -> list[Chunk]:
    """Split one page of cleaned text into overlapping word-window chunks."""
    if not 0 <= overlap_words < chunk_words:
        raise ValueError("overlap_words must be >= 0 and smaller than chunk_words")
    words = text.split()
    chunks: list[Chunk] = []
    start = 0
    while start < len(words):
        end = _window_end(words, start, chunk_words)
        piece = words[start:end]
        chunks.append(Chunk(page_number, len(chunks), " ".join(piece), len(piece)))
        if end == len(words):
            break
        start = max(end - overlap_words, start + 1)
    return chunks


def _window_end(words: list[str], start: int, chunk_words: int) -> int:
    """Pick the window end, preferring a sentence boundary in the second half of the window."""
    end = min(start + chunk_words, len(words))
    if end == len(words):
        return end
    for candidate in range(end, start + chunk_words // 2, -1):
        if words[candidate - 1].endswith(SENTENCE_ENDINGS):
            return candidate
    return end
