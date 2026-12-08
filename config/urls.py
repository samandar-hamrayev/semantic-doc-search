"""Root URL configuration."""

from __future__ import annotations

from django.contrib import admin
from django.urls import include, path

from config import views

urlpatterns = [
    path("", views.home, name="home"),
    path("documents/", include("documents.urls")),
    path("health/", views.health, name="health"),
    path("admin/", admin.site.urls),
]
