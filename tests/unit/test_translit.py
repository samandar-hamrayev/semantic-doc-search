"""Tests for Uzbek Cyrillic to Latin transliteration."""

from __future__ import annotations

import pytest

from core.translit import to_latin


@pytest.mark.parametrize(
    ("cyrillic", "latin"),
    [
        ("ўқиш", "o'qish"),
        ("ғалла", "g'alla"),
        ("ҳақ", "haq"),
        ("шахар", "shaxar"),
        ("чой", "choy"),
        ("ёз", "yoz"),
        ("юрт", "yurt"),
        ("ярим", "yarim"),
        ("цех", "tsex"),
        ("мажлис", "majlis"),
    ],
)
def test_transliterates_letters_and_digraphs(cyrillic: str, latin: str) -> None:
    assert to_latin(cyrillic) == latin


def test_reads_e_as_ye_at_word_start_and_after_vowel() -> None:
    assert to_latin("ер иерархия келди") == "yer iyerarxiya keldi"


def test_handles_separator_signs() -> None:
    assert to_latin("маъно съезд альбом") == "ma'no s'yezd albom"


def test_preserves_case() -> None:
    assert to_latin("Шаҳар ШАҲАР") == "Shahar SHAHAR"


def test_leaves_latin_digits_and_punctuation_unchanged() -> None:
    assert to_latin("Modda 12, «Ish haqi»!") == "Modda 12, «Ish haqi»!"
