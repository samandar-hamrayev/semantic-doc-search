"""Test settings: fast, offline and independent of collected static files."""

from __future__ import annotations

import tempfile
from pathlib import Path

from config.settings import *  # noqa: F403

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Tests run on a bind-mounted tree without collected static files; Django serves them directly.
MIDDLEWARE = [m for m in MIDDLEWARE if "whitenoise" not in m]  # noqa: F405

MEDIA_ROOT = Path(tempfile.gettempdir()) / "semsearch-test-media"

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

EMBEDDER_BACKEND = "fake"
RERANK_ENABLED = False
