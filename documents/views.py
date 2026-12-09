"""HTTP views for uploading, listing and deleting documents."""

from __future__ import annotations

from django.conf import settings
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from documents import repositories, services
from documents.exceptions import UploadError
from documents.forms import UploadForm

LIST_CHANGED_EVENT = "documents-changed"


@require_GET
def document_list(request: HttpRequest) -> HttpResponse:
    """Render the document list partial."""
    return _render_list(request)


@require_POST
def upload(request: HttpRequest) -> HttpResponse:
    """Validate and store an uploaded PDF, then re-render the upload form."""
    form = UploadForm(request.POST, request.FILES)
    uploaded = None
    if form.is_valid():
        try:
            uploaded = services.upload_document(form.cleaned_data["file"])
        except UploadError as exc:
            form.add_error("file", str(exc))
    context = {"form": form, "uploaded": uploaded, "max_upload_mb": settings.MAX_UPLOAD_MB}
    response = render(request, "documents/_upload_form.html", context)
    if uploaded is not None:
        response["HX-Trigger"] = LIST_CHANGED_EVENT
    return response


@require_POST
def delete(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a document and re-render the list."""
    if not services.delete_document(pk):
        raise Http404
    return _render_list(request)


@require_GET
def serve_file(request: HttpRequest, pk: int) -> FileResponse:
    """Stream the stored PDF inline so the browser can open it at a #page anchor."""
    document = repositories.get_document(pk)
    if document is None or not document.file.storage.exists(document.file.name):
        raise Http404
    return FileResponse(
        document.file.open("rb"), content_type="application/pdf", filename=document.title
    )


def _render_list(request: HttpRequest) -> HttpResponse:
    """Render the list partial, polling only while some document is being indexed."""
    documents = repositories.list_documents()
    context = {
        "documents": documents,
        "has_active": any(d.is_active for d in documents),
        "current_model": settings.EMBEDDING_MODEL,
    }
    return render(request, "documents/_list.html", context)
