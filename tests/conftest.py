"""Shared fixtures: a small Uzbek PDF generated on the fly (no binary files in git)."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURE_PAGES = [
    "Mehnat kodeksi. Ushbu kodeks mehnat munosabatlarini tartibga soladi.",
    "Ish haqi xodimning malakasi va bajarilgan ish hajmiga qarab hisoblanadi.",
    "Yillik mehnat ta'tili kamida o'n besh ish kunidan iborat bo'ladi.",
]


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    import pymupdf

    path = tmp_path / "sample.pdf"
    with pymupdf.open() as doc:
        for text in FIXTURE_PAGES:
            page = doc.new_page()
            page.insert_textbox(pymupdf.Rect(72, 72, 520, 760), text, fontsize=12)
        doc.new_page()
        doc.save(path)
    return path
