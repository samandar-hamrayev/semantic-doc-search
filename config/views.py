"""Project-level views: health check."""

from __future__ import annotations

import logging

from django.db import DatabaseError, connection
from django.http import HttpRequest, JsonResponse

from documents.embedder import get_embedder

logger = logging.getLogger(__name__)


def health(request: HttpRequest) -> JsonResponse:
    """Report database reachability and whether the embedding model is loaded."""
    model_loaded = get_embedder().is_loaded
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Health check: database is unreachable")
        return JsonResponse({"db": "error", "model_loaded": model_loaded}, status=503)
    return JsonResponse({"db": "ok", "model_loaded": model_loaded})
