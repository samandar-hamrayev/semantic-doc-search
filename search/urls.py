"""URL routes for search."""

from __future__ import annotations

from django.urls import path

from search import views

app_name = "search"

urlpatterns = [
    path("", views.index, name="index"),
    path("search/", views.results, name="results"),
    path("api/search/", views.api_search, name="api"),
]
