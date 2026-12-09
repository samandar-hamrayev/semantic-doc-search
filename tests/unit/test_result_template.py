"""Tests that passage text is escaped when rendered."""

from __future__ import annotations

from django.template.loader import render_to_string

from core.evidence import Excerpt
from search.services import SearchResult


def test_result_card_escapes_passage_text() -> None:
    evil = "<script>alert(1)</script>"
    part = Excerpt("oldin ", evil, " keyin", False, False)
    result = SearchResult(1, "a.pdf", 2, evil, part, part, evil, 0.7, 70, "high")

    html = render_to_string("search/_result_item.html", {"result": result})

    assert "&lt;script&gt;" in html
    assert "<script>" not in html
    assert "result-card__evidence" in html
