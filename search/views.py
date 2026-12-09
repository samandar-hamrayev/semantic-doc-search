"""Search page, HTMX results partial and JSON API."""

from __future__ import annotations

import time
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from documents.repositories import active_count, ready_exists
from search.services import SearchResult, search

QUERY_MAX_LENGTH = 500


@require_GET
def index(request: HttpRequest) -> HttpResponse:
    """Render the search page without results."""
    return render(request, "search/index.html", _page_context(""))


@require_GET
def results(request: HttpRequest) -> HttpResponse:
    """Run a search; return the results partial for HTMX or the full page otherwise."""
    query = request.GET.get("q", "").strip()[:QUERY_MAX_LENGTH]
    is_htmx = bool(request.headers.get("HX-Request"))
    started = time.perf_counter()
    found = search(query) if query else []
    context = _page_context(query) | {
        "results": found,
        "elapsed_ms": round((time.perf_counter() - started) * 1000) if found else None,
        "has_ready_documents": bool(found) or ready_exists(),
        "indexing_count": active_count(),
        "document_count": len({result.document_id for result in found}),
        "is_htmx": is_htmx,
    }
    template = "search/_results.html" if is_htmx else "search/index.html"
    return render(request, template, context)


def _page_context(query: str) -> dict[str, Any]:
    """Context shared by the full search page: query, example chips and upload limit."""
    return {
        "query": query,
        "examples": settings.SEARCH_EXAMPLES,
        "max_upload_mb": settings.MAX_UPLOAD_MB,
        "score_high": settings.SCORE_HIGH_PERCENT,
        "score_mid": settings.SCORE_MID_PERCENT,
    }


@require_GET
def api_search(request: HttpRequest) -> JsonResponse:
    """Return search results as JSON: GET /api/search/?q=...&limit=..."""
    query = request.GET.get("q", "").strip()[:QUERY_MAX_LENGTH]
    if not query:
        return JsonResponse({"error": "q parametri bo'sh bo'lmasligi kerak."}, status=400)
    limit = _parse_limit(request.GET.get("limit"))
    if limit is None:
        message = f"limit 1 dan {settings.RESULTS_LIMIT} gacha butun son bo'lishi kerak."
        return JsonResponse({"error": message}, status=400)
    results = [_result_json(result) for result in search(query, limit)]
    return JsonResponse({"query": query, "count": len(results), "results": results})


def _parse_limit(raw: str | None) -> int | None:
    """Parse the limit parameter; None if it is not an integer in 1..RESULTS_LIMIT."""
    if raw is None or raw == "":
        return settings.RESULTS_LIMIT
    if not raw.isdigit() or not 1 <= int(raw) <= settings.RESULTS_LIMIT:
        return None
    return int(raw)


def _result_json(result: SearchResult) -> dict[str, object]:
    """Serialize one result; percent and score are the same number used for ordering."""
    file_url = reverse("documents:file", args=[result.document_id])
    return {
        "document_id": result.document_id,
        "document": result.document_title,
        "page": result.page_number,
        "percent": result.percent,
        "score": round(result.score, 4),
        "text": result.text,
        "evidence": result.evidence,
        "url": f"{file_url}#page={result.page_number}",
    }
