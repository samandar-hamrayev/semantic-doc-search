FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_RETRIES=10

RUN useradd --create-home --uid 1000 app
WORKDIR /app

# Model weights come first so code and dependency changes never re-download ~2.3 GB.
ENV MODELS_DIR=/models
RUN pip install huggingface_hub==2.6.0
COPY scripts/download_models.py /opt/download_models.py
ARG EMBEDDING_MODEL=BAAI/bge-m3
RUN --mount=type=cache,target=/root/.cache/hf \
    HF_HOME=/root/.cache/hf/home MODELS_STAGING_DIR=/root/.cache/hf/models \
    python /opt/download_models.py "$EMBEDDING_MODEL"
ENV HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

# CPU-only wheel: ~200 MB instead of 2+ GB of CUDA libraries.
RUN pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements.txt -r requirements-dev.txt

# The reranker (~2.3 GB) is baked only when RERANK_ENABLED=true is passed as BAKE_RERANKER.
ARG BAKE_RERANKER=false
ARG RERANK_MODEL=BAAI/bge-reranker-v2-m3
RUN --mount=type=cache,target=/root/.cache/hf \
    if [ "$BAKE_RERANKER" = "true" ]; then \
        HF_HUB_OFFLINE=0 HF_HOME=/root/.cache/hf/home MODELS_STAGING_DIR=/root/.cache/hf/models \
        python /opt/download_models.py "$RERANK_MODEL"; \
    fi

COPY --chown=app:app . .
RUN DJANGO_SECRET_KEY=build python manage.py collectstatic --noinput \
    && mkdir -p media \
    && chown -R app:app /app

USER app
EXPOSE 8000
ENTRYPOINT ["scripts/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "-c", "gunicorn.conf.py"]
