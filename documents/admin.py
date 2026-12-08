"""Admin registrations for documents."""

from __future__ import annotations

from django.contrib import admin

from documents.models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """Read-mostly admin view of uploaded documents."""

    list_display = ("title", "status", "pages_done", "page_count", "created_at")
    list_filter = ("status",)
    search_fields = ("title", "sha256")
