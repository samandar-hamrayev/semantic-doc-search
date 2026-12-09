"""Background indexing: extract, clean, chunk, embed and store every page of a PDF."""

from __future__ import annotations

import logging

from django.conf import settings
from django.utils import timezone

from core.chunking import split_into_chunks
from core.embeddings import Embedder
from core.pdf import count_pages, iter_pages
from core.sentences import split_sentences
from core.textnorm import clean, normalize
from documents import repositories
from documents.embedder import get_embedder
from documents.exceptions import DocumentGone
from documents.models import Chunk, Document, DocumentStatus, Sentence

logger = logging.getLogger(__name__)

ERROR_MESSAGE_LIMIT = 500


class IndexingService:
    """Index one document page by page, reporting progress on the document row."""

    def __init__(
        self,
        embedder: Embedder,
        chunk_words: int,
        overlap_words: int,
        batch_size: int,
        sentence_min_chars: int,
        sentence_max_chars: int,
    ) -> None:
        self.embedder = embedder
        self.chunk_words = chunk_words
        self.overlap_words = overlap_words
        self.batch_size = batch_size
        self.sentence_min_chars = sentence_min_chars
        self.sentence_max_chars = sentence_max_chars

    @classmethod
    def from_settings(cls) -> IndexingService:
        """Build the service from Django settings."""
        return cls(
            get_embedder(),
            settings.CHUNK_WORDS,
            settings.CHUNK_OVERLAP_WORDS,
            settings.EMBED_BATCH_SIZE,
            settings.SENTENCE_MIN_CHARS,
            settings.SENTENCE_MAX_CHARS,
        )

    def index(self, document_id: int) -> None:
        """Index a document, marking it ready, no_text or failed; exit quietly if it is gone."""
        document = repositories.get_document(document_id)
        if document is None:
            logger.info("Document %s no longer exists; skipping", document_id)
            return
        try:
            self._index(document)
        except DocumentGone:
            logger.info("Document %s was deleted during indexing", document_id)
        except Exception as exc:
            logger.exception("Indexing failed for document %s", document_id)
            repositories.update_document(
                document_id,
                status=DocumentStatus.FAILED,
                error_message=str(exc)[:ERROR_MESSAGE_LIMIT],
            )

    def _index(self, document: Document) -> None:
        """Run the page loop and write the final status."""
        path = document.file.path
        self._require(
            document.pk,
            status=DocumentStatus.PROCESSING,
            page_count=count_pages(path),
            pages_done=0,
            text_pages=0,
            error_message="",
        )
        repositories.delete_chunks(document.pk)
        text_pages = 0
        pending: list[Chunk] = []
        for page_number, raw_text in iter_pages(path):
            chunks = self._chunk_page(document, page_number, raw_text)
            text_pages += bool(chunks)
            pending.extend(chunks)
            if len(pending) >= self.batch_size:
                self._store(pending)
                pending = []
            self._require(document.pk, pages_done=page_number, text_pages=text_pages)
        self._store(pending)
        repositories.fill_search_vectors(document.pk)
        status = DocumentStatus.READY if text_pages else DocumentStatus.NO_TEXT
        self._require(
            document.pk,
            status=status,
            indexed_at=timezone.now(),
            embedding_model=self.embedder.model_id,
        )
        logger.info("Indexed document %s: %s (%s text pages)", document.pk, status, text_pages)

    def _chunk_page(self, document: Document, page_number: int, raw_text: str) -> list[Chunk]:
        """Turn one page of raw text into unsaved Chunk rows."""
        pieces = split_into_chunks(
            clean(raw_text), page_number, self.chunk_words, self.overlap_words
        )
        return [
            Chunk(
                document=document,
                page_number=piece.page_number,
                chunk_index=piece.chunk_index,
                text=piece.text,
                text_normalized=normalize(piece.text),
                word_count=piece.word_count,
            )
            for piece in pieces
        ]

    def _store(self, chunks: list[Chunk]) -> None:
        """Embed the normalized text of chunks and of their sentences, then insert both."""
        if not chunks:
            return
        vectors = self.embedder.embed_passages([chunk.text_normalized for chunk in chunks])
        for chunk, vector in zip(chunks, vectors, strict=True):
            chunk.embedding = vector
        # bulk_create sets primary keys on PostgreSQL, so sentences can reference the chunks.
        repositories.insert_chunks(chunks)
        repositories.insert_sentences(self._sentences(chunks))

    def _sentences(self, chunks: list[Chunk]) -> list[Sentence]:
        """Split every chunk into sentences and embed them all in one batched call."""
        rows = [
            (chunk, index, span)
            for chunk in chunks
            for index, span in enumerate(
                split_sentences(chunk.text, self.sentence_min_chars, self.sentence_max_chars)
            )
        ]
        texts = [normalize(chunk.text[span.start : span.end]) for chunk, _, span in rows]
        vectors = self.embedder.embed_passages(texts) if texts else []
        return [
            Sentence(chunk=chunk, index=index, start=span.start, end=span.end, embedding=vector)
            for (chunk, index, span), vector in zip(rows, vectors, strict=True)
        ]

    @staticmethod
    def _require(document_id: int, **fields: object) -> None:
        """Update the document row or stop indexing if it has been deleted."""
        if not repositories.update_document(document_id, **fields):
            raise DocumentGone(document_id)
