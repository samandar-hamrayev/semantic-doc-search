"""Project-level views: health check."""

from __future__ import annotations

import logging

from django.db import DatabaseError, connection
from django.http import HttpRequest, JsonResponse

from documents.embedder import get_embedder
from search.reranker import get_reranker

logger = logging.getLogger(__name__)


def health(request: HttpRequest) -> JsonResponse:
    """Report database reachability, embedding model state and reranker mode."""
    status = {
        "model_loaded": get_embedder().is_loaded,
        "reranker": "enabled" if get_reranker().is_enabled else "disabled",
    }
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Health check: database is unreachable")
        return JsonResponse({"db": "error", **status}, status=503)
    return JsonResponse({"db": "ok", **status})
