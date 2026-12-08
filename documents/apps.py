"""App configuration for documents."""

from __future__ import annotations

from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    """Configuration of the documents app."""

    name = "documents"
    default_auto_field = "django.db.models.BigAutoField"
