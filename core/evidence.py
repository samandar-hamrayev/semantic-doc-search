"""Pick the sentence that best explains a result and cut a snippet window around it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SentenceScore:
    """A sentence of a passage, as char offsets, with its similarity to the query."""

    start: int
    end: int
    score: float


@dataclass(frozen=True)
class Evidence:
    """Char range of the evidence sentence(s) in the passage and its best sentence score."""

    start: int
    end: int
    score: float


@dataclass(frozen=True)
class Excerpt:
    """Plain-text parts of a passage: text before, the evidence, text after, and cut markers."""

    before: str
    evidence: str
    after: str
    cut_start: bool
    cut_end: bool


def pick_evidence(sentences: list[SentenceScore], delta: float) -> Evidence | None:
    """Best-scoring sentence, extended to an adjacent sentence whose score is within `delta`."""
    if not sentences:
        return None
    best = max(range(len(sentences)), key=lambda i: (sentences[i].score, -i))
    top = sentences[best]
    close = [
        i
        for i in (best - 1, best + 1)
        if 0 <= i < len(sentences) and top.score - sentences[i].score < delta
    ]
    if not close:
        return Evidence(top.start, top.end, top.score)
    other = sentences[max(close, key=lambda i: (sentences[i].score, -i))]
    return Evidence(min(top.start, other.start), max(top.end, other.end), top.score)


def whole(text: str, evidence: Evidence | None) -> Excerpt:
    """The full passage split into before/evidence/after with no cuts (for the expandable view)."""
    if evidence is None:
        return Excerpt(text, "", "", False, False)
    return Excerpt(
        text[: evidence.start],
        text[evidence.start : evidence.end],
        text[evidence.end :],
        False,
        False,
    )


def excerpt(text: str, evidence: Evidence | None, window: int) -> Excerpt:
    """Cut about `window` chars centred on the evidence without splitting words."""
    if len(text) <= window:
        return whole(text, evidence)
    if evidence is None:
        end = _word_boundary(text, window)
        return Excerpt(text[:end].rstrip(), "", "", False, True)
    length = evidence.end - evidence.start
    if length >= window:
        return Excerpt(
            "",
            text[evidence.start : evidence.end],
            "",
            evidence.start > 0,
            evidence.end < len(text),
        )
    start, end = _window(text, evidence, window, (window - length) // 2)
    return Excerpt(
        text[start : evidence.start],
        text[evidence.start : evidence.end],
        text[evidence.end : end],
        start > 0,
        end < len(text),
    )


def _window(text: str, evidence: Evidence, window: int, pad: int) -> tuple[int, int]:
    """Word-aligned [start, end) of about `window` chars that contains the whole evidence."""
    start = min(_word_boundary(text, max(0, evidence.start - pad)), evidence.start)
    end = max(_word_boundary_forward(text, start + window), evidence.end)
    if end >= len(text):
        end = len(text)
        start = min(_word_boundary(text, max(0, end - window)), evidence.start)
    return start, end


def _word_boundary(text: str, index: int) -> int:
    """Move an index back to just after the nearest preceding space so words are not cut."""
    if index <= 0 or index >= len(text):
        return max(0, min(index, len(text)))
    space = text.rfind(" ", 0, index)
    return space + 1 if space >= 0 else 0


def _word_boundary_forward(text: str, index: int) -> int:
    """Move an index forward to the next space so words are not cut."""
    if index >= len(text):
        return len(text)
    space = text.find(" ", index)
    return space if space >= 0 else len(text)
