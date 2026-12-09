"""Integration tests for hybrid search over indexed documents."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from documents.models import Document, DocumentStatus
from documents.repositories import update_document
from documents.services import upload_document
from search.services import search

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def indexed_pdf(sample_pdf: Path) -> int:
    upload = SimpleUploadedFile("mehnat.pdf", sample_pdf.read_bytes())
    return upload_document(upload).pk


def test_finds_the_page_that_answers_the_query(indexed_pdf: int) -> None:
    results = search("ish haqi qanday hisoblanadi")

    assert results[0].page_number == 2
    assert results[0].document_title == "mehnat.pdf"


def test_results_are_sorted_by_displayed_percent(indexed_pdf: int) -> None:
    results = search("mehnat ta'tili")

    percents = [r.percent for r in results]
    assert percents == sorted(percents, reverse=True)
    assert len({(r.document_id, r.page_number) for r in results}) == len(results)


def test_cyrillic_query_matches_latin_text(indexed_pdf: int) -> None:
    assert search("Иш ҳақи ҳисобланади")[0].page_number == 2


def test_documents_not_ready_are_excluded(indexed_pdf: int) -> None:
    update_document(indexed_pdf, status=DocumentStatus.PROCESSING)

    assert search("ish haqi") == []


def test_blank_query_returns_nothing() -> None:
    assert search("   ") == []


def test_results_partial_and_full_page(client: Client, indexed_pdf: int) -> None:
    partial = client.get("/search/", {"q": "ish haqi"}, HTTP_HX_REQUEST="true").content.decode()
    full = client.get("/search/", {"q": "ish haqi"}).content.decode()

    assert "2-sahifa" in partial and "<html" not in partial
    assert "2-sahifa" in full and "<html" in full


def test_results_show_evidence_sentence_and_link_to_page(client: Client, indexed_pdf: int) -> None:
    body = client.get("/search/", {"q": "ish haqi"}, HTTP_HX_REQUEST="true").content.decode()

    evidence = body.split("result-card__evidence", 1)[1].split("</p>", 1)[0]
    assert "Ish haqi xodimning malakasi" in evidence
    assert f"/documents/{indexed_pdf}/file/#page=2" in body


def test_file_view_serves_pdf_inline(client: Client, indexed_pdf: int) -> None:
    response = client.get(f"/documents/{indexed_pdf}/file/")

    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"].startswith("inline")
    assert b"".join(response.streaming_content).startswith(b"%PDF")


class KeywordReranker:
    """Fake cross-encoder: passages mentioning ta'til are highly relevant, others are not."""

    is_enabled = True

    def warm_up(self) -> None:
        pass

    def rerank(self, query: str, passages: list[str], scores: list[float]) -> list[float]:
        return [0.97 if "ta'til" in passage else 0.05 for passage in passages]


def test_reranker_sets_order_and_displayed_percent(
    monkeypatch: pytest.MonkeyPatch, indexed_pdf: int
) -> None:
    monkeypatch.setattr("search.services.get_reranker", KeywordReranker)

    results = search("ish haqi")

    assert results[0].page_number == 3
    assert results[0].percent == 97
    assert [r.percent for r in results[1:]] == [5] * (len(results) - 1)


def test_reranker_only_sees_the_cosine_shortlist(
    monkeypatch: pytest.MonkeyPatch, settings: Any, indexed_pdf: int
) -> None:
    seen: list[int] = []

    class CountingReranker(KeywordReranker):
        def rerank(self, query: str, passages: list[str], scores: list[float]) -> list[float]:
            seen.append(len(passages))
            return super().rerank(query, passages, scores)

    settings.RERANK_CANDIDATES = 2
    monkeypatch.setattr("search.services.get_reranker", CountingReranker)

    results = search("mehnat ta'tili ish haqi")

    assert seen == [2]
    assert len(results) <= 2


def test_no_results_message(client: Client) -> None:
    response = client.get("/search/", {"q": "ish haqi"}, HTTP_HX_REQUEST="true")

    assert "Hech narsa topilmadi" in response.content.decode()


def test_results_warn_about_documents_still_indexing(client: Client, indexed_pdf: int) -> None:
    Document.objects.create(
        title="yangi.pdf",
        file="documents/yangi.pdf",
        sha256="x",
        size_bytes=1,
        status=DocumentStatus.PROCESSING,
    )

    body = client.get("/search/", {"q": "ish haqi"}, HTTP_HX_REQUEST="true").content.decode()

    assert "1 ta hujjat hali indekslanmoqda" in body
    assert "<title>ish haqi — Semantik qidiruv</title>" in body


def test_weak_best_result_shows_low_confidence_notice(
    client: Client, settings: Any, indexed_pdf: int
) -> None:
    settings.SCORE_MID_PERCENT = 101
    settings.SCORE_HIGH_PERCENT = 102

    body = client.get("/search/", {"q": "ish haqi"}, HTTP_HX_REQUEST="true").content.decode()

    assert "Aniq mos parcha topilmadi" in body
    assert "Qisman mos" in body
