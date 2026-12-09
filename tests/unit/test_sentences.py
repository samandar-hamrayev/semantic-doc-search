"""Tests for Uzbek sentence splitting."""

from __future__ import annotations

import pytest

from core.sentences import split_sentences


def _texts(text: str, min_chars: int = 5, max_chars: int = 400) -> list[str]:
    return [text[s.start : s.end] for s in split_sentences(text, min_chars, max_chars)]


def test_splits_on_period_followed_by_capital() -> None:
    assert _texts("Ish haqi beriladi. Ta'til 15 kun.") == ["Ish haqi beriladi.", "Ta'til 15 kun."]


def test_keeps_dates_and_decimals_together() -> None:
    text = "Aholisi 277,6 ming kishi (2026.07.01). Ko'chalar soni 262 ta."

    assert _texts(text) == ["Aholisi 277,6 ming kishi (2026.07.01).", "Ko'chalar soni 262 ta."]
    assert len(_texts("Maydoni 631.29 km2 ni tashkil etadi.")) == 1


def test_does_not_split_after_initial_or_abbreviation() -> None:
    assert _texts("A. Navoiy ko'chasi. Keyin", min_chars=1) == ["A. Navoiy ko'chasi.", "Keyin"]
    assert len(_texts("Toshkent sh. Yunusobod t. Bu", min_chars=1)) == 1


def test_cyrillic_capital_starts_a_sentence() -> None:
    assert len(_texts("Иш ҳақи тўланади. Таътил берилади.")) == 2


def test_merges_short_fragments_forward() -> None:
    text = "256-modda. Ish haqini to'lash shakllari va joyi."

    spans = split_sentences(text, min_chars=25, max_chars=400)

    assert len(spans) == 1
    assert spans[0].start == 0


def test_splits_overlong_sentence_at_semicolon() -> None:
    text = "a " * 150 + "; " + "b " * 150 + "end."

    spans = split_sentences(text, min_chars=25, max_chars=400)

    assert len(spans) == 2
    assert all(span.end - span.start <= 400 for span in spans)
    assert text[spans[0].start : spans[0].end].endswith(";")


@pytest.mark.parametrize(
    "text",
    [
        "  Birinchi gap. Ikkinchi gap! Uchinchi gap?  ",
        "Иш ҳақи тўланади. «Таътил» берилади. 2026 yilda kuchga kiradi.",
        "Qisqa. Bu esa ancha uzunroq jumla bo'lib, birlashtirilishi kerak. Oxiri",
    ],
)
def test_spans_cover_text_in_order(text: str) -> None:
    spans = split_sentences(text, min_chars=10, max_chars=400)

    assert all(a.end <= b.start for a, b in zip(spans, spans[1:], strict=False))
    assert all(text[s.start : s.end] == text[s.start : s.end].strip() for s in spans)
    assert " ".join(text[s.start : s.end] for s in spans) == text.strip()


def test_blank_text_has_no_sentences() -> None:
    assert split_sentences("   ", 25, 400) == []


def test_short_tail_of_a_split_long_sentence_joins_previous_piece() -> None:
    text = "so'z " * 75 + "oxiri, o'sha xodim ishdan"

    pieces = _texts(text.strip(), min_chars=25, max_chars=380)

    assert pieces[-1].endswith("oxiri, o'sha xodim ishdan")
    assert all(len(piece) >= 25 for piece in pieces)
