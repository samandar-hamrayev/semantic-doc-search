"""Page-by-page text extraction from PDF files."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path


def count_pages(path: str | Path) -> int:
    """Return the number of pages in a PDF file."""
    import pymupdf

    with pymupdf.open(path) as doc:
        return doc.page_count


def iter_pages(path: str | Path) -> Iterator[tuple[int, str]]:
    """Yield (1-based page number, raw text) for every page of a PDF file."""
    import pymupdf

    with pymupdf.open(path) as doc:
        for index, page in enumerate(doc):
            yield index + 1, page.get_text("text")
