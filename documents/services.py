"""Use-cases for uploading and deleting documents."""

from __future__ import annotations

import hashlib
import logging

from django.core.files.uploadedfile import UploadedFile
from django.db import IntegrityError, transaction

from documents import repositories
from documents.exceptions import UploadError
from documents.models import Document, DocumentStatus
from documents.tasks import index_document

logger = logging.getLogger(__name__)

DUPLICATE_MESSAGE = "Bu fayl allaqachon yuklangan."


def upload_document(upload: UploadedFile) -> Document:
    """Store a validated PDF, reject duplicates and queue it for indexing."""
    sha256 = _sha256(upload)
    if repositories.sha256_exists(sha256):
        raise UploadError(DUPLICATE_MESSAGE)
    document = Document(title=upload.name or f"{sha256}.pdf", sha256=sha256, size_bytes=upload.size)
    try:
        with transaction.atomic():
            document.file.save(f"{sha256}.pdf", upload, save=False)
            document.save()
    except IntegrityError as exc:
        document.file.delete(save=False)
        raise UploadError(DUPLICATE_MESSAGE) from exc
    # Enqueue after commit so the worker never looks for a row that is not visible yet.
    transaction.on_commit(lambda: index_document.delay(document.pk))
    logger.info("Uploaded document %s (%s)", document.pk, sha256)
    return document


def delete_document(document_id: int) -> bool:
    """Delete a document, its chunks and its file; False if it does not exist."""
    document = repositories.get_document(document_id)
    if document is None:
        return False
    storage, name = document.file.storage, document.file.name
    document.delete()
    transaction.on_commit(lambda: storage.delete(name))
    logger.info("Deleted document %s", document_id)
    return True


def reindex_document(document_id: int) -> bool:
    """Reset a document's progress and queue it for indexing again; False if it does not exist."""
    reset = repositories.update_document(
        document_id, status=DocumentStatus.QUEUED, pages_done=0, error_message=""
    )
    if reset:
        transaction.on_commit(lambda: index_document.delay(document_id))
    return reset


def _sha256(upload: UploadedFile) -> str:
    """Hash an uploaded file without loading it into memory at once."""
    digest = hashlib.sha256()
    for block in upload.chunks():
        digest.update(block)
    upload.seek(0)
    return digest.hexdigest()
