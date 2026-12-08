"""Celery tasks for documents."""

from __future__ import annotations

from celery import shared_task

from documents.indexing import IndexingService


@shared_task(name="documents.tasks.index_document")
def index_document(document_id: int) -> None:
    """Index one uploaded document in the background."""
    IndexingService.from_settings().index(document_id)
