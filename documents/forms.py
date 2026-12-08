"""Upload form with file validation."""

from __future__ import annotations

from django import forms
from django.conf import settings
from django.core.files.uploadedfile import UploadedFile

PDF_MAGIC = b"%PDF"


class UploadForm(forms.Form):
    """Accept one PDF file within the configured size limit."""

    file = forms.FileField(error_messages={"required": "Fayl tanlanmagan."})

    def clean_file(self) -> UploadedFile:
        """Reject non-PDF extensions, non-PDF content and oversized files."""
        upload: UploadedFile = self.cleaned_data["file"]
        if not (upload.name or "").lower().endswith(".pdf"):
            raise forms.ValidationError("Faqat PDF fayl yuklash mumkin.")
        if upload.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(
                f"Fayl hajmi {settings.MAX_UPLOAD_MB} MB dan oshmasligi kerak."
            )
        header = upload.read(len(PDF_MAGIC))
        upload.seek(0)
        if header != PDF_MAGIC:
            raise forms.ValidationError("Fayl PDF formatida emas.")
        return upload
