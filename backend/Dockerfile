# USAM backend — production image.
# Multi-stage: build wheels, then a slim runtime. Target: Python 3.12 (per requirements note).
# Pinned by digest (multi-arch index of python:3.12-slim, pushed 2026-11-28). To update: read the
# new digest of the tag on Docker Hub, change it here, rebuild and run the tests.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

# System deps: build tools for psycopg/Pillow, libpq for runtime, curl for healthcheck.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev curl fonts-dejavu-core libraqm0 \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first (layer cache).
COPY requirements/ requirements/
RUN pip install --upgrade pip && pip install -r requirements/production.txt

# App source.
COPY . .

# Bake the semantic-search model into the image at BUILD time (about 470 MB of weights plus
# CPU torch), so the first request and every start never download anything. On by default; a
# slim image without the model: --build-arg PRELOAD_EMBEDDING_MODEL=false. The runtime env
# below points the app at the baked folder and forbids hub downloads (HF_HUB_OFFLINE accepts
# true/false). See docs/search-embeddings.md.
# shortcut: this step was written without building an image (the build host has no room).
# .github/workflows/docker-ci.yml builds it both ways; trust its first green run, not this note.
ARG PRELOAD_EMBEDDING_MODEL=true
ARG SEARCH_EMBEDDING_MODEL_PATH=/opt/models/e5-small
RUN if [ "$PRELOAD_EMBEDDING_MODEL" = "true" ]; then \
      pip install -r requirements/embeddings.txt \
      && python -m apps.search.model_fetch "$SEARCH_EMBEDDING_MODEL_PATH" \
      && chmod -R a+rX "$SEARCH_EMBEDDING_MODEL_PATH" \
      && rm -rf /root/.cache/huggingface; \
    fi
# (the download cache is removed in the same layer: the model is already saved to the folder,
# and keeping the cache would store the weights twice)
ENV SEARCH_EMBEDDING_MODEL_PATH=${SEARCH_EMBEDDING_MODEL_PATH} \
    HF_HOME=/opt/hf-cache \
    HF_HUB_OFFLINE=${PRELOAD_EMBEDDING_MODEL} \
    TRANSFORMERS_OFFLINE=${PRELOAD_EMBEDDING_MODEL}

# Non-root runtime user.
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/staticfiles /app/media \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# Liveness probe for the web role (passes for worker/beat). See healthcheck.py.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "/app/healthcheck.py"]

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["web"]
