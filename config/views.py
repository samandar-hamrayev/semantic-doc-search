"""Project-level views: health check and home page."""

from __future__ import annotations

import logging

from django.db import DatabaseError, connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render

logger = logging.getLogger(__name__)


def health(request: HttpRequest) -> JsonResponse:
    """Report whether the database answers a trivial query."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Health check: database is unreachable")
        return JsonResponse({"db": "error"}, status=503)
    return JsonResponse({"db": "ok"})


def home(request: HttpRequest) -> HttpResponse:
    """Render the landing page."""
    return render(request, "home.html")
