"""Uzbek Cyrillic to Latin transliteration."""

from __future__ import annotations

CYRILLIC_TO_LATIN: dict[str, str] = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "е": "e",
    "ё": "yo",
    "ж": "j",
    "з": "z",
    "и": "i",
    "й": "y",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "x",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "sh",
    "ъ": "'",
    "ы": "i",
    "ь": "",
    "э": "e",
    "ю": "yu",
    "я": "ya",
    "ў": "o'",
    "қ": "q",
    "ғ": "g'",
    "ҳ": "h",
}

# Cyrillic "е" is read as "ye" at the start of a word and after a vowel or separator sign.
_YE_AFTER = set("аеёиоуэюяўъь")


def to_latin(text: str) -> str:
    """Transliterate Uzbek Cyrillic characters to Uzbek Latin, leaving others unchanged."""
    out: list[str] = []
    for i, char in enumerate(text):
        lower = char.lower()
        latin = CYRILLIC_TO_LATIN.get(lower)
        if latin is None:
            out.append(char)
            continue
        prev = text[i - 1].lower() if i > 0 else ""
        if lower == "е" and (not prev.isalpha() or prev in _YE_AFTER):
            latin = "ye"
        if char != lower:
            latin = _match_case(latin, text[i + 1 : i + 2])
        out.append(latin)
    return "".join(out)


def _match_case(latin: str, next_char: str) -> str:
    """Capitalize a transliterated uppercase letter; fully upper-case it inside upper-case words."""
    if next_char.isupper():
        return latin.upper()
    return latin[:1].upper() + latin[1:]
