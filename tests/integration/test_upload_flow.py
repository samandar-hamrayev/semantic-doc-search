"""Integration tests for upload, background indexing and deletion."""

from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from documents.exceptions import UploadError
from documents.models import Chunk, Document, DocumentStatus, Sentence
from documents.services import delete_document, reindex_document, upload_document
from documents.tasks import index_document

pytestmark = pytest.mark.django_db(transaction=True)


def _upload(path: Path, name: str = "kodeks.pdf") -> SimpleUploadedFile:
    return SimpleUploadedFile(name, path.read_bytes(), content_type="application/pdf")


def _blank_pdf(tmp_path: Path) -> Path:
    import pymupdf

    path = tmp_path / "scan.pdf"
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(path)
    return path


def test_upload_indexes_document_page_by_page(sample_pdf: Path) -> None:
    document = upload_document(_upload(sample_pdf))

    document.refresh_from_db()
    assert document.status == DocumentStatus.READY
    assert (document.page_count, document.pages_done, document.text_pages) == (4, 4, 3)
    pages = set(Chunk.objects.filter(document=document).values_list("page_number", flat=True))
    assert pages == {1, 2, 3}
    chunk = Chunk.objects.get(document=document, page_number=3)
    assert "ta'tili" in chunk.text_normalized
    assert chunk.search_vector is not None
    assert not Chunk.objects.filter(embedding__isnull=True).exists()
    assert document.embedding_model == "hash"
    sentences = Sentence.objects.filter(chunk__document=document)
    assert sentences.count() >= 3
    assert all(len(s.embedding) == settings.EMBEDDING_DIM for s in sentences)


def test_duplicate_upload_is_rejected(sample_pdf: Path) -> None:
    upload_document(_upload(sample_pdf))

    with pytest.raises(UploadError, match="allaqachon yuklangan"):
        upload_document(_upload(sample_pdf, name="copy.pdf"))
    assert Document.objects.count() == 1


def test_pdf_without_text_layer_is_marked_no_text(tmp_path: Path) -> None:
    document = upload_document(_upload(_blank_pdf(tmp_path)))

    document.refresh_from_db()
    assert document.status == DocumentStatus.NO_TEXT
    assert not Chunk.objects.filter(document=document).exists()


def test_delete_removes_chunks_and_file(sample_pdf: Path) -> None:
    document = upload_document(_upload(sample_pdf))
    file_path = Path(document.file.path)

    assert delete_document(document.pk)

    assert not Chunk.objects.exists()
    assert not Sentence.objects.exists()
    assert not file_path.exists()


def test_task_for_missing_document_exits_quietly() -> None:
    index_document(999_999)

    assert not Document.objects.exists()


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("notes.txt", b"%PDF-1.7", "Faqat PDF"),
        ("fake.pdf", b"hello world", "PDF formatida emas"),
    ],
)
def test_upload_view_rejects_invalid_files(
    client: Client, name: str, content: bytes, message: str
) -> None:
    response = client.post("/documents/upload/", {"file": SimpleUploadedFile(name, content)})

    assert message in response.content.decode()
    assert not Document.objects.exists()


def test_upload_view_triggers_list_refresh(client: Client, sample_pdf: Path) -> None:
    response = client.post("/documents/upload/", {"file": _upload(sample_pdf)})

    assert response["HX-Trigger"] == "documents-changed"
    assert "yuklandi" in response.content.decode()


def _make_document(status: str) -> Document:
    return Document.objects.create(
        title=f"{status}.pdf",
        file=f"documents/{status}.pdf",
        sha256=status,
        size_bytes=1,
        status=status,
    )


def test_list_polls_only_while_indexing(client: Client) -> None:
    _make_document(DocumentStatus.READY)
    body = client.get("/documents/").content.decode()
    assert "every 3s" not in body
    assert 'aria-label="«ready.pdf» ni o\'chirish"' in body

    _make_document(DocumentStatus.PROCESSING)
    assert "every 3s" in client.get("/documents/").content.decode()


def test_reindex_rebuilds_chunks(sample_pdf: Path) -> None:
    document = upload_document(_upload(sample_pdf))
    before = set(Chunk.objects.values_list("pk", flat=True))

    assert reindex_document(document.pk)

    document.refresh_from_db()
    assert document.status == DocumentStatus.READY
    assert before.isdisjoint(Chunk.objects.values_list("pk", flat=True))
    assert not reindex_document(999_999)


def test_upload_view_accepts_several_files(
    client: Client, sample_pdf: Path, tmp_path: Path
) -> None:
    files = [_upload(sample_pdf, "a.pdf"), _upload(_blank_pdf(tmp_path), "b.pdf")]

    response = client.post("/documents/upload/", {"file": files})

    assert "2 ta fayl yuklandi" in response.content.decode()
    assert Document.objects.count() == 2


def test_upload_view_reports_bad_file_and_keeps_good_one(client: Client, sample_pdf: Path) -> None:
    files = [_upload(sample_pdf, "yaxshi.pdf"), SimpleUploadedFile("yomon.txt", b"%PDF-1.7")]

    body = client.post("/documents/upload/", {"file": files}).content.decode()

    assert "«yomon.txt»: Faqat PDF" in body
    assert "«yaxshi.pdf» yuklandi" in body
    assert Document.objects.count() == 1


def test_upload_view_without_files_asks_for_one(client: Client) -> None:
    body = client.post("/documents/upload/", {}).content.decode()

    assert "Fayl tanlanmagan." in body
