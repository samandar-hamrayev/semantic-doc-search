"""Tests for text cleaning and normalization."""

from __future__ import annotations

import pytest

from core.textnorm import clean, normalize, unify_apostrophes


@pytest.mark.parametrize("variant", ["oʻrta", "o‘rta", "o’rta", "o`rta", "oʼrta", "o´rta"])
def test_unifies_apostrophe_variants(variant: str) -> None:
    assert unify_apostrophes(variant) == "o'rta"


def test_repairs_hyphenation_across_line_breaks() -> None:
    assert clean("hisob-\nlanadi") == "hisoblanadi"


def test_keeps_hyphen_inside_a_line() -> None:
    assert clean("ijtimoiy-iqtisodiy") == "ijtimoiy-iqtisodiy"


def test_drops_page_number_lines_and_collapses_whitespace() -> None:
    assert clean("Birinchi  qator\n\n  12 \nIkkinchi\tqator") == "Birinchi qator Ikkinchi qator"


def test_normalizes_mixed_script_query() -> None:
    assert normalize("Иш ҳақи oʻrtacha") == "Ish haqi o'rtacha"


def test_normalize_makes_cyrillic_and_latin_forms_equal() -> None:
    assert normalize("Ўзбекистон Республикаси") == normalize("Oʻzbekiston Respublikasi")


def test_normalize_keeps_case() -> None:
    assert normalize("Mehnat Kodeksi") == "Mehnat Kodeksi"
