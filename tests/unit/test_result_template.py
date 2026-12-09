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
    assert "Juda mos" in html


def test_htmx_results_swap_the_query_input_out_of_band() -> None:
    html = render_to_string(
        "search/_results.html", {"query": "ish haqi", "results": [], "is_htmx": True}
    )

    assert 'id="q"' in html and 'hx-swap-oob="true"' in html
    assert 'value="ish haqi"' in html


def test_full_page_results_do_not_duplicate_the_query_input() -> None:
    html = render_to_string("search/_results.html", {"query": "ish haqi", "results": []})

    assert 'id="q"' not in html


def test_no_lone_ellipsis_when_context_is_empty() -> None:
    part = Excerpt("", "Uzun eng mos jumla.", "", True, True)
    result = SearchResult(1, "a.pdf", 2, "matn", part, part, "x", 0.7, 70, "high")

    html = render_to_string("search/_result_item.html", {"result": result})

    assert html.count("result-card__context") == 0
