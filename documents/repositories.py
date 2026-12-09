"""ORM queries for documents and chunks."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.contrib.postgres.search import SearchVector
from django.utils import timezone

from documents.models import ACTIVE_STATUSES, Chunk, Document, DocumentStatus, Sentence


def list_documents() -> list[Document]:
    """Return all documents, newest first."""
    return list(Document.objects.all())


def all_document_ids() -> list[int]:
    """Return the ids of every document."""
    return list(Document.objects.values_list("pk", flat=True))


def ready_exists() -> bool:
    """Whether at least one document is fully indexed."""
    return Document.objects.filter(status=DocumentStatus.READY).exists()


def active_count() -> int:
    """Number of documents still queued or being indexed."""
    return Document.objects.filter(status__in=ACTIVE_STATUSES).count()


def get_document(document_id: int) -> Document | None:
    """Return one document or None if it does not exist."""
    return Document.objects.filter(pk=document_id).first()


def sha256_exists(sha256: str) -> bool:
    """Whether a document with this content hash is already stored."""
    return Document.objects.filter(sha256=sha256).exists()


def update_document(document_id: int, **fields: Any) -> bool:
    """Update fields without save() so a deleted row is never recreated; False if it is gone."""
    fields["updated_at"] = timezone.now()
    return Document.objects.filter(pk=document_id).update(**fields) > 0


def delete_chunks(document_id: int) -> None:
    """Remove every chunk of a document."""
    Chunk.objects.filter(document_id=document_id).delete()


def insert_chunks(chunks: Iterable[Chunk]) -> None:
    """Insert chunks in one statement."""
    Chunk.objects.bulk_create(chunks)


def insert_sentences(sentences: Iterable[Sentence]) -> None:
    """Insert sentences in one statement."""
    Sentence.objects.bulk_create(sentences)


def fill_search_vectors(document_id: int) -> None:
    """Compute the full-text vector of every chunk of a document in one UPDATE."""
    Chunk.objects.filter(document_id=document_id).update(
        search_vector=SearchVector("text_normalized", config="simple")
    )
