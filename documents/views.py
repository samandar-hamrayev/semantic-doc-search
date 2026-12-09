"""HTTP views for uploading, listing and deleting documents."""

from __future__ import annotations

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from documents import repositories, services
from documents.exceptions import UploadError
from documents.forms import UploadForm
from documents.models import Document

LIST_CHANGED_EVENT = "documents-changed"
NO_FILE_MESSAGE = "Fayl tanlanmagan."


@require_GET
def document_list(request: HttpRequest) -> HttpResponse:
    """Render the document list partial."""
    return _render_list(request)


@require_POST
def upload(request: HttpRequest) -> HttpResponse:
    """Validate and store one or more uploaded PDFs, then re-render the upload form."""
    files = request.FILES.getlist("file")
    uploaded: list[Document] = []
    errors: list[str] = [] if files else [NO_FILE_MESSAGE]
    for upload_file in files:
        document, error = _upload_one(upload_file)
        if document is not None:
            uploaded.append(document)
        else:
            errors.append(f"«{upload_file.name}»: {error}")
    context = {
        "uploaded_message": _uploaded_message(uploaded),
        "errors": errors,
        "max_upload_mb": settings.MAX_UPLOAD_MB,
    }
    response = render(request, "documents/_upload_form.html", context)
    if uploaded:
        response["HX-Trigger"] = LIST_CHANGED_EVENT
    return response


def _upload_one(upload_file: UploadedFile) -> tuple[Document | None, str]:
    """Validate and store one file; return the document or the Uzbek error message."""
    form = UploadForm(files={"file": upload_file})
    if not form.is_valid():
        return None, form.errors["file"][0]
    try:
        return services.upload_document(form.cleaned_data["file"]), ""
    except UploadError as exc:
        return None, str(exc)


def _uploaded_message(uploaded: list[Document]) -> str:
    """Confirmation text for the stored files, empty when nothing was stored."""
    if len(uploaded) == 1:
        return f"«{uploaded[0].title}» yuklandi, indekslash navbatga qo'yildi."
    if uploaded:
        return f"{len(uploaded)} ta fayl yuklandi, indekslash navbatga qo'yildi."
    return ""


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
