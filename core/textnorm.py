"""Text cleaning and normalization shared by indexing and search."""

from __future__ import annotations

import re

from core.translit import to_latin

APOSTROPHE_VARIANTS = "‘’ʻʼ`´′"
_APOSTROPHE_TABLE = str.maketrans(dict.fromkeys(APOSTROPHE_VARIANTS, "'"))

_HYPHENATED_BREAK = re.compile(r"(\w)-\n(\w)")
_DIGITS_ONLY_LINE = re.compile(r"^\s*\d+\s*$", re.MULTILINE)
_WHITESPACE = re.compile(r"\s+")


def unify_apostrophes(text: str) -> str:
    """Replace every apostrophe variant used in Uzbek Latin with a plain ASCII apostrophe."""
    return text.translate(_APOSTROPHE_TABLE)


def clean(text: str) -> str:
    """Repair line-break hyphenation, drop page-number lines and collapse whitespace."""
    text = _HYPHENATED_BREAK.sub(r"\1\2", text)
    text = _DIGITS_ONLY_LINE.sub("", text)
    return _WHITESPACE.sub(" ", text).strip()


def normalize(text: str) -> str:
    """Produce the Latin, apostrophe-unified form used for embeddings and full-text search."""
    return to_latin(unify_apostrophes(clean(text)))
