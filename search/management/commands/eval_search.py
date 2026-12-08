"""Evaluate search quality on labelled queries and write eval/RESULTS.md."""

from __future__ import annotations

import time
from argparse import ArgumentParser
from pathlib import Path
from typing import Any

import yaml
from django.conf import settings
from django.core.management.base import BaseCommand

from core.evaluation import Expected, QueryOutcome, Summary, first_relevant_rank, summarize
from search.reranker import get_reranker
from search.services import search

EVAL_K = 10


class Command(BaseCommand):
    """Run every labelled query through search() and report hit@1, recall@10 and MRR@10."""

    help = "Evaluate search on eval/queries.yaml."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--queries", default="eval/queries.yaml")
        parser.add_argument("--output", default="eval/RESULTS.md")
        parser.add_argument("--rerank", action="store_true", help="Force the reranker on")

    def handle(self, *args: Any, **options: Any) -> None:
        if options["rerank"]:
            settings.RERANK_ENABLED = True
            get_reranker.cache_clear()
        spec = yaml.safe_load(Path(options["queries"]).read_text(encoding="utf-8"))
        outcomes = [self._run(item, spec["documents"]) for item in spec["queries"]]
        summary = summarize(outcomes)
        report = _report(outcomes, summary, _label())
        Path(options["output"]).write_text(report, encoding="utf-8")
        self.stdout.write(report)

    def _run(self, item: dict[str, Any], documents: dict[str, str]) -> QueryOutcome:
        """Search one labelled query and locate the first relevant result."""
        expected = Expected(documents[item["document"]], frozenset(item["pages"]))
        started = time.perf_counter()
        results = search(item["query"], EVAL_K)
        seconds = time.perf_counter() - started
        ranked = [(result.document_title, result.page_number) for result in results]
        return QueryOutcome(item["query"], first_relevant_rank(ranked, expected), seconds)


def _label() -> str:
    """Describe the configuration being evaluated."""
    mode = f"reranker {settings.RERANK_MODEL}" if settings.RERANK_ENABLED else "cosine"
    return f"{settings.EMBEDDING_MODEL} + {mode}"


def _report(outcomes: list[QueryOutcome], summary: Summary, label: str) -> str:
    """Render the per-query table and the summary as Markdown."""
    rows = "\n".join(
        f"| {outcome.query} | {outcome.rank or '—'} | {outcome.seconds:.2f} |"
        for outcome in outcomes
    )
    return (
        f"# Search evaluation: {label}\n\n"
        f"| Metric | Value |\n|---|---|\n"
        f"| Queries | {summary.queries} |\n"
        f"| hit@1 | {summary.hit_at_1:.3f} |\n"
        f"| recall@{EVAL_K} | {summary.recall_at_k:.3f} |\n"
        f"| MRR@{EVAL_K} | {summary.mrr_at_k:.3f} |\n"
        f"| Mean latency, s | {summary.mean_seconds:.2f} |\n\n"
        f"| Query | First relevant rank | Seconds |\n|---|---|---|\n{rows}\n"
    )
