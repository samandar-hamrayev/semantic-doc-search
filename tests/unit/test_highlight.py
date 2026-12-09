"""Tests for snippet windows and highlighting."""

from __future__ import annotations

from core.highlight import highlight, query_terms, snippet


def test_query_terms_are_latin_lowercase_and_long_enough() -> None:
    assert query_terms("Иш ҳақи oʻrtacha va", 3) == ["ish", "haqi", "o'rtacha"]


def test_highlights_words_with_suffixes() -> None:
    assert highlight("Ish haqining miqdori", ["haqi"]) == "Ish <mark>haqining</mark> miqdori"


def test_highlights_cyrillic_words_for_latin_terms() -> None:
    assert highlight("Иш ҳақи тўланади", ["haqi"]) == "Иш <mark>ҳақи</mark> тўланади"


def test_escapes_html_in_text() -> None:
    result = highlight("<script>alert(1)</script> haqi", ["haqi"])

    assert "<script>" not in result
    assert "&lt;script&gt;" in result
    assert result.endswith("<mark>haqi</mark>")


def test_snippet_centres_on_first_match_with_ellipses() -> None:
    text = " ".join(["boshqa"] * 100) + " ish haqi " + " ".join(["matn"] * 100)

    result = snippet(text, ["haqi"], window=120)

    assert result.startswith("…") and result.endswith("…")
    assert "<mark>haqi</mark>" in result
    assert len(result) < 200


def test_short_text_is_returned_whole() -> None:
    assert snippet("Qisqa matn", ["matn"], window=350) == "Qisqa <mark>matn</mark>"


def test_short_terms_only_match_whole_words() -> None:
    assert highlight("Ish ishlab ishbay", ["ish"]) == "<mark>Ish</mark> ishlab ishbay"
