"""Gunicorn configuration: one process so heavy models are loaded exactly once."""

from __future__ import annotations

import os
from typing import Any

bind = f"0.0.0.0:{os.environ.get('GUNICORN_PORT', '8000')}"
workers = 1
threads = 4
timeout = 120
accesslog = "-"
errorlog = "-"


def post_worker_init(worker: Any) -> None:
    """Load the models before serving so the first search is not slow."""
    from documents.embedder import get_embedder
    from search.reranker import get_reranker

    get_embedder().warm_up()
    get_reranker().warm_up()
