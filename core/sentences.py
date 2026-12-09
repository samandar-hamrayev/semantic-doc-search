"""Rule-based sentence splitting for Uzbek Latin and Cyrillic text."""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.textnorm import unify_apostrophes

# Ending punctuation and closing quotes, then whitespace, then something that starts a sentence:
# an upper-case letter (Latin or Cyrillic), a digit, or an opening quote or bracket.
_BOUNDARY = re.compile(r"""([.!?…]+["'»“”„)\]]*)(\s+)(?=["'«„“(\[]?[\dA-ZÀ-ÖØ-ÞА-ЯЁЎҚҒҲ])""")
_SECONDARY = re.compile(r"[;,]\s+")
_WORD_BEFORE = re.compile(r"(\S+)$")

# Tokens whose trailing period is not a sentence end (initials, titles, place abbreviations).
ABBREVIATIONS = frozenset(
    {"sh", "t", "v", "k", "y", "yy", "mas", "prof", "akad", "dr", "st"}
    | {"ш", "т", "в", "к", "й", "йй", "мас", "проф", "акад", "др", "ст"}
)


@dataclass(frozen=True)
class Span:
    """Character offsets [start, end) of one sentence inside the original text."""

    start: int
    end: int


def split_sentences(text: str, min_chars: int, max_chars: int) -> list[Span]:
    """Return sentence spans of `text`; short fragments merge forward, long ones split on ; or ,."""
    begin, finish = len(text) - len(text.lstrip()), len(text.rstrip())
    if begin >= finish:
        return []
    spans: list[Span] = []
    start = begin
    for match in _BOUNDARY.finditer(text, begin, finish):
        if not _is_abbreviation(text, match.start()):
            spans.append(Span(start, match.end(1)))
            start = match.end(2)
    spans.append(Span(start, finish))
    merged = _merge_short(spans, min_chars)
    pieces = [piece for span in merged for piece in _split_long(text, span, max_chars)]
    return _merge_short(pieces, min_chars)


def _is_abbreviation(text: str, punctuation_at: int) -> bool:
    """Whether the token before the punctuation is an initial or a known abbreviation."""
    found = _WORD_BEFORE.search(text, 0, punctuation_at)
    if found is None:
        return False
    token = unify_apostrophes(found.group(1)).strip("\"'«»“”„()[]").lower()
    return (len(token) == 1 and token.isalpha()) or token in ABBREVIATIONS


def _merge_short(spans: list[Span], min_chars: int) -> list[Span]:
    """Join spans shorter than min_chars to the next span; a short last span joins the previous."""
    merged: list[Span] = []
    pending: int | None = None
    for index, span in enumerate(spans):
        start = span.start if pending is None else pending
        if span.end - start < min_chars and index < len(spans) - 1:
            pending = start
            continue
        merged.append(Span(start, span.end))
        pending = None
    # A chunk often ends mid-sentence; a lone tail fragment would make a meaningless evidence.
    if len(merged) > 1 and merged[-1].end - merged[-1].start < min_chars:
        tail = merged.pop()
        merged[-1] = Span(merged[-1].start, tail.end)
    return merged


def _split_long(text: str, span: Span, max_chars: int) -> list[Span]:
    """Split a span longer than max_chars at the last ; or , (else space) before the limit."""
    pieces: list[Span] = []
    start = span.start
    while span.end - start > max_chars:
        limit = start + max_chars
        secondary = list(_SECONDARY.finditer(text, start, limit))
        if secondary:
            cut, resume = secondary[-1].start() + 1, secondary[-1].end()
        else:
            space = text.rfind(" ", start, limit)
            if space <= start:
                break
            cut, resume = space, space + 1
        pieces.append(Span(start, cut))
        start = resume
    pieces.append(Span(start, span.end))
    return pieces
