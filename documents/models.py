"""Document and chunk models."""

from __future__ import annotations

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models
from pgvector.django import HnswIndex, VectorField


class DocumentStatus(models.TextChoices):
    """Lifecycle of a document's indexing job."""

    QUEUED = "queued", "Navbatda"
    PROCESSING = "processing", "Qayta ishlanmoqda"
    READY = "ready", "Tayyor"
    NO_TEXT = "no_text", "Matn topilmadi"
    FAILED = "failed", "Xato"


ACTIVE_STATUSES = (DocumentStatus.QUEUED, DocumentStatus.PROCESSING)


class Document(models.Model):
    """An uploaded PDF file and its indexing progress."""

    title = models.CharField(max_length=255)
    file = models.FileField(upload_to="documents/")
    sha256 = models.CharField(max_length=64, unique=True)
    size_bytes = models.PositiveBigIntegerField()
    page_count = models.PositiveIntegerField(null=True, blank=True)
    pages_done = models.PositiveIntegerField(default=0)
    text_pages = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=16, choices=DocumentStatus.choices, default=DocumentStatus.QUEUED
    )
    error_message = models.TextField(blank=True)
    embedding_model = models.CharField(max_length=128, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    indexed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"], name="document_status_idx"),
            models.Index(fields=["-created_at"], name="document_created_idx"),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def is_active(self) -> bool:
        """Whether the document is still waiting for or undergoing indexing."""
        return self.status in ACTIVE_STATUSES


class Chunk(models.Model):
    """A passage of one page with its embedding and full-text vector."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    page_number = models.PositiveIntegerField()
    chunk_index = models.PositiveIntegerField()
    text = models.TextField()
    text_normalized = models.TextField()
    word_count = models.PositiveIntegerField()
    embedding = VectorField(dimensions=settings.EMBEDDING_DIM, null=True, blank=True)
    search_vector = SearchVectorField(null=True, blank=True)

    class Meta:
        indexes = [
            HnswIndex(
                name="chunk_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
            GinIndex(fields=["search_vector"], name="chunk_search_vector_gin"),
            models.Index(fields=["document", "page_number"], name="chunk_document_page_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "page_number", "chunk_index"], name="chunk_position_unique"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document_id}:{self.page_number}:{self.chunk_index}"


class Sentence(models.Model):
    """One sentence of a chunk with its own embedding, used to pick the evidence sentence."""

    chunk = models.ForeignKey(Chunk, on_delete=models.CASCADE, related_name="sentences")
    index = models.PositiveIntegerField()
    start = models.PositiveIntegerField()
    end = models.PositiveIntegerField()
    embedding = VectorField(dimensions=settings.EMBEDDING_DIM)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["chunk", "index"], name="sentence_position_unique")
        ]

    def __str__(self) -> str:
        return f"{self.chunk_id}:{self.index}"
