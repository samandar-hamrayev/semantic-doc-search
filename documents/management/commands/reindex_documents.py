"""Queue documents for re-indexing, e.g. after a model or chunking change."""

from __future__ import annotations

from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from documents import repositories, services
from documents.indexing import IndexingService


class Command(BaseCommand):
    """Re-index the given documents or all of them."""

    help = "Queue documents for re-indexing."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("ids", nargs="*", type=int, help="Document ids")
        parser.add_argument("--all", action="store_true", help="Re-index every document")
        parser.add_argument(
            "--sync", action="store_true", help="Index in this process instead of the worker"
        )

    def handle(self, *args: Any, **options: Any) -> None:
        ids: list[int] = repositories.all_document_ids() if options["all"] else options["ids"]
        if not ids:
            raise CommandError("Pass document ids or --all.")
        if options["sync"]:
            service = IndexingService.from_settings()
            for document_id in ids:
                service.index(document_id)
            self.stdout.write(self.style.SUCCESS(f"Indexed {len(ids)} documents."))
            return
        queued = sum(services.reindex_document(document_id) for document_id in ids)
        self.stdout.write(self.style.SUCCESS(f"Queued {queued} of {len(ids)} documents."))
