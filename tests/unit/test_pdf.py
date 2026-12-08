"""Tests for PDF text extraction."""

from __future__ import annotations

from pathlib import Path

from core.pdf import count_pages, iter_pages
from tests.conftest import FIXTURE_PAGES


def test_counts_pages(sample_pdf: Path) -> None:
    assert count_pages(sample_pdf) == len(FIXTURE_PAGES) + 1


def test_extracts_text_per_page_with_one_based_numbers(sample_pdf: Path) -> None:
    pages = dict(iter_pages(sample_pdf))

    assert "Ish haqi" in pages[2]
    assert "ta'tili" in pages[3]


def test_blank_page_has_no_text(sample_pdf: Path) -> None:
    pages = dict(iter_pages(sample_pdf))

    assert pages[len(FIXTURE_PAGES) + 1].strip() == ""
