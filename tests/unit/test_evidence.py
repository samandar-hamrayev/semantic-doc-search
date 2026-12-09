"""Tests for evidence sentence picking and snippet windows."""

from __future__ import annotations

from core.evidence import Evidence, SentenceScore, excerpt, pick_evidence, whole


def _scores(*values: float) -> list[SentenceScore]:
    return [SentenceScore(i * 10, i * 10 + 9, value) for i, value in enumerate(values)]


def test_picks_highest_scoring_sentence() -> None:
    assert pick_evidence(_scores(0.3, 0.8, 0.4), delta=0.02) == Evidence(10, 19, 0.8)


def test_extends_to_adjacent_sentence_within_delta() -> None:
    assert pick_evidence(_scores(0.3, 0.8, 0.79), delta=0.02) == Evidence(10, 29, 0.8)


def test_does_not_extend_to_non_adjacent_sentence() -> None:
    assert pick_evidence(_scores(0.79, 0.1, 0.8), delta=0.02) == Evidence(20, 29, 0.8)


def test_prefers_earlier_sentence_on_tie() -> None:
    assert pick_evidence(_scores(0.5, 0.1, 0.5), delta=0.0) == Evidence(0, 9, 0.5)


def test_no_sentences_gives_no_evidence() -> None:
    assert pick_evidence([], delta=0.02) is None


def _long_text() -> tuple[str, Evidence]:
    text = " ".join(["oldin"] * 140) + " Bu eng mos jumla. " + " ".join(["keyin"] * 60)
    start = text.index("Bu eng")
    return text, Evidence(start, start + len("Bu eng mos jumla."), 0.9)


def test_excerpt_centres_window_on_evidence() -> None:
    text, evidence = _long_text()

    part = excerpt(text, evidence, window=350)

    assert part.cut_start and part.cut_end
    assert part.evidence == "Bu eng mos jumla."
    assert len(part.before) + len(part.evidence) + len(part.after) <= 350 + 10


def test_excerpt_keeps_long_evidence_whole() -> None:
    text = "a " * 300
    part = excerpt(text, Evidence(10, 500, 0.9), window=100)

    assert part.evidence == text[10:500]
    assert part.before == part.after == ""


def test_short_text_is_returned_whole() -> None:
    part = excerpt("Qisqa matn. Mos jumla.", Evidence(12, 22, 0.9), window=350)

    assert (part.before, part.evidence, part.after) == ("Qisqa matn. ", "Mos jumla.", "")
    assert not part.cut_start and not part.cut_end


def test_excerpt_parts_rejoin_to_original_slice() -> None:
    text, evidence = _long_text()

    part = excerpt(text, evidence, window=350)

    assert part.before + part.evidence + part.after in text


def test_excerpt_without_evidence_starts_at_text_start() -> None:
    text = "boshi " + "so'z " * 200

    part = excerpt(text, None, window=100)

    assert part.before.startswith("boshi") and part.cut_end and not part.evidence


def test_whole_splits_full_passage() -> None:
    assert whole("abc def", Evidence(4, 7, 0.5)).evidence == "def"
