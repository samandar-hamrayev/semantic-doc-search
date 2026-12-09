"""Snippet windows and query-term highlighting that returns escaped, safe HTML."""

from __future__ import annotations

import html
import re

from core.textnorm import unify_apostrophes
from core.translit import to_latin

ELLIPSIS = "…"
# Shorter terms must match a whole word: "ish" should not light up "ishlab" or "ishbay".
MIN_PREFIX_MATCH_LENGTH = 4
_WORD = re.compile(r"[\w']+")


def _term_key(word: str) -> str:
    """Compare words in one script and case: Latin, lower-case, plain apostrophes."""
    return to_latin(unify_apostrophes(word)).lower().strip("'")


def query_terms(query: str, min_length: int) -> list[str]:
    """Extract distinct comparison keys of query words that are long enough to highlight."""
    keys = (_term_key(word) for word in _WORD.findall(unify_apostrophes(query)))
    return list(dict.fromkeys(key for key in keys if len(key) >= min_length))


def _matches(text: str, terms: list[str]) -> list[tuple[int, int]]:
    """Return (start, end) spans of words matching a term exactly or, if long enough, by prefix."""
    spans = []
    for match in _WORD.finditer(text):
        key = _term_key(match.group())
        if any(_is_match(key, term) for term in terms):
            spans.append(match.span())
    return spans


def _is_match(key: str, term: str) -> bool:
    """Exact match, or a suffixed form of a term long enough to be a meaningful stem."""
    return key == term or (len(term) >= MIN_PREFIX_MATCH_LENGTH and key.startswith(term))


def highlight(text: str, terms: list[str]) -> str:
    """Escape text and wrap matching words in <mark>."""
    parts: list[str] = []
    cursor = 0
    for start, end in _matches(text, terms):
        parts.append(html.escape(text[cursor:start]))
        parts.append(f"<mark>{html.escape(text[start:end])}</mark>")
        cursor = end
    parts.append(html.escape(text[cursor:]))
    return "".join(parts)


def snippet(text: str, terms: list[str], window: int) -> str:
    """Cut a window of about `window` chars around the first match and highlight it."""
    if len(text) <= window:
        return highlight(text, terms)
    spans = _matches(text, terms)
    first = spans[0][0] if spans else 0
    start = _word_boundary(text, max(0, first - window // 3))
    end = _word_boundary(text, min(len(text), start + window))
    prefix = ELLIPSIS if start > 0 else ""
    suffix = ELLIPSIS if end < len(text) else ""
    return prefix + highlight(text[start:end].strip(), terms) + suffix


def _word_boundary(text: str, index: int) -> int:
    """Move an index back to the nearest preceding space so words are not cut."""
    if index <= 0 or index >= len(text):
        return index
    space = text.rfind(" ", 0, index)
    return space + 1 if space > 0 else index
