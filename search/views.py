"""Search page, HTMX results partial."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from search.services import search

QUERY_MAX_LENGTH = 500


@require_GET
def index(request: HttpRequest) -> HttpResponse:
    """Render the search page without results."""
    return render(request, "search/index.html", {"query": ""})


@require_GET
def results(request: HttpRequest) -> HttpResponse:
    """Run a search; return the results partial for HTMX or the full page otherwise."""
    query = request.GET.get("q", "").strip()[:QUERY_MAX_LENGTH]
    context = {"query": query, "results": search(query) if query else []}
    template = "search/_results.html" if request.headers.get("HX-Request") else "search/index.html"
    return render(request, template, context)
