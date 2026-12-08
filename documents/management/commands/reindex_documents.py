"""Queue documents for re-indexing, e.g. after a model or chunking change."""

from __future__ import annotations

from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from documents import repositories, services


class Command(BaseCommand):
    """Re-index the given documents or all of them."""

    help = "Queue documents for re-indexing."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("ids", nargs="*", type=int, help="Document ids")
        parser.add_argument("--all", action="store_true", help="Re-index every document")

    def handle(self, *args: Any, **options: Any) -> None:
        ids: list[int] = repositories.all_document_ids() if options["all"] else options["ids"]
        if not ids:
            raise CommandError("Pass document ids or --all.")
        queued = sum(services.reindex_document(document_id) for document_id in ids)
        self.stdout.write(self.style.SUCCESS(f"Queued {queued} of {len(ids)} documents."))
