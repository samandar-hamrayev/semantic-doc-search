"""Integration tests for indexing failures and concurrent deletion."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from documents.models import Chunk, Document, DocumentStatus
from documents.services import upload_document

pytestmark = pytest.mark.django_db(transaction=True)


def test_document_deleted_mid_indexing_is_not_recreated(
    monkeypatch: pytest.MonkeyPatch, sample_pdf: Path
) -> None:
    def pages_then_delete(path: str) -> Iterator[tuple[int, str]]:
        yield 1, "Birinchi sahifa matni."
        Document.objects.all().delete()
        yield 2, "Ikkinchi sahifa matni."

    monkeypatch.setattr("documents.indexing.iter_pages", pages_then_delete)

    upload_document(SimpleUploadedFile("kodeks.pdf", sample_pdf.read_bytes()))

    assert not Document.objects.exists()
    assert not Chunk.objects.exists()


def test_unreadable_pdf_is_marked_failed() -> None:
    broken = SimpleUploadedFile("broken.pdf", b"%PDF-1.7 this is not really a pdf")

    document = upload_document(broken)

    document.refresh_from_db()
    assert document.status == DocumentStatus.FAILED
    assert document.error_message


def test_deleting_missing_document_returns_404(client: Client) -> None:
    assert client.post("/documents/999999/delete/").status_code == 404


def test_file_view_returns_404_for_missing_document(client: Client) -> None:
    assert client.get("/documents/999999/file/").status_code == 404
