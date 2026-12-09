"""Django settings driven by environment variables."""

from __future__ import annotations

import logging
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_SECRET_KEY = "change-me-in-production"


def env_str(name: str, default: str) -> str:
    """Read a string environment variable."""
    return os.environ.get(name, default)


def env_bool(name: str, default: bool) -> bool:
    """Read a boolean environment variable."""
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    """Read an integer environment variable."""
    return int(os.environ.get(name, default))


def env_optional_int(name: str) -> int | None:
    """Read an integer environment variable that may be unset or empty."""
    value = os.environ.get(name, "").strip()
    return int(value) if value else None


def env_list(name: str, default: str) -> list[str]:
    """Read a comma-separated environment variable."""
    return [item.strip() for item in env_str(name, default).split(",") if item.strip()]


SECRET_KEY = env_str("DJANGO_SECRET_KEY", DEFAULT_SECRET_KEY)
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "*")

if SECRET_KEY == DEFAULT_SECRET_KEY and not DEBUG:
    logging.getLogger(__name__).warning("DJANGO_SECRET_KEY is the default value; set it in .env")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "documents",
    "search",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env_str("POSTGRES_DB", "semsearch"),
        "USER": env_str("POSTGRES_USER", "semsearch"),
        "PASSWORD": env_str("POSTGRES_PASSWORD", "semsearch"),
        "HOST": env_str("POSTGRES_HOST", "db"),
        "PORT": env_int("POSTGRES_PORT", 5432),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Embeddings
MODELS_DIR = env_str("MODELS_DIR", "/models")
EMBEDDER_BACKEND = env_str("EMBEDDER_BACKEND", "sentence_transformers")
EMBEDDING_MODEL = env_str("EMBEDDING_MODEL", "BAAI/bge-m3")
EMBEDDING_DIM = env_int("EMBEDDING_DIM", 1024)
EMBED_BATCH_SIZE = env_int("EMBED_BATCH_SIZE", 16)
# Extra text prepended to queries/passages, for models whose config has no prompts ("\n" allowed).
EMBEDDING_QUERY_PREFIX = env_str("EMBEDDING_QUERY_PREFIX", "").replace("\\n", "\n")
EMBEDDING_PASSAGE_PREFIX = env_str("EMBEDDING_PASSAGE_PREFIX", "").replace("\\n", "\n")
TORCH_NUM_THREADS = env_optional_int("TORCH_NUM_THREADS")

# Reranking (opt-in: adds ~2.3 GB of RAM and image size)
RERANK_ENABLED = env_bool("RERANK_ENABLED", False)
RERANK_MODEL = env_str("RERANK_MODEL", "BAAI/bge-reranker-v2-m3")
RERANK_CANDIDATES = env_int("RERANK_CANDIDATES", 20)

# Indexing
CHUNK_WORDS = env_int("CHUNK_WORDS", 150)
CHUNK_OVERLAP_WORDS = env_int("CHUNK_OVERLAP_WORDS", 30)
MAX_UPLOAD_MB = env_int("MAX_UPLOAD_MB", 50)
SENTENCE_MIN_CHARS = env_int("SENTENCE_MIN_CHARS", 25)
SENTENCE_MAX_CHARS = env_int("SENTENCE_MAX_CHARS", 400)

# Search
VECTOR_CANDIDATES = env_int("VECTOR_CANDIDATES", 30)
FTS_CANDIDATES = env_int("FTS_CANDIDATES", 30)
RESULTS_LIMIT = env_int("RESULTS_LIMIT", 10)
DEDUPE_BY_PAGE = env_bool("DEDUPE_BY_PAGE", True)
SNIPPET_CHARS = env_int("SNIPPET_CHARS", 350)
SEARCH_EXAMPLES = env_list(
    "SEARCH_EXAMPLES",
    "ish haqi qanday hisoblanadi,pensiyaga necha yoshda chiqiladi,"
    "yillik ta'til necha kun,Toshkentdagi kuchli yer silkinishi",
)
# Evidence: an adjacent sentence this close to the best one is highlighted with it.
EVIDENCE_DELTA = float(env_str("EVIDENCE_DELTA", "0.02"))
# Colour bands of the displayed percentage (relative closeness, not a probability).
SCORE_HIGH_PERCENT = env_int("SCORE_HIGH_PERCENT", 60)
SCORE_MID_PERCENT = env_int("SCORE_MID_PERCENT", 45)

# Celery: Redis is only the broker; task state lives in Document.status.
CELERY_BROKER_URL = env_str("REDIS_URL", "redis://redis:6379/0")
CELERY_TASK_IGNORE_RESULT = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": env_str("LOG_LEVEL", "INFO")},
}
