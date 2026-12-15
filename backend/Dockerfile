# USAM backend — production image.
# Multi-stage: build wheels, then a slim runtime. Target: Python 3.12 (per requirements note).
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

# System deps: build tools for psycopg/Pillow, libpq for runtime, curl for healthcheck.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first (layer cache).
COPY requirements/ requirements/
RUN pip install --upgrade pip && pip install -r requirements/production.txt

# App source.
COPY . .

# Optional, off by default: bake the semantic-search model into the image (about 470 MB of
# weights plus torch). Build with --build-arg PRELOAD_EMBEDDING_MODEL=true, then set
# SEARCH_EMBEDDING_MODEL_PATH to the same folder at run time. See docs/search-embeddings.md.
# shortcut: this step was written without building an image (the build host has no room).
ARG PRELOAD_EMBEDDING_MODEL=false
ARG SEARCH_EMBEDDING_MODEL_PATH=/opt/models/e5-small
RUN if [ "$PRELOAD_EMBEDDING_MODEL" = "true" ]; then \
      pip install -r requirements/embeddings.txt \
      && python -m apps.search.model_fetch "$SEARCH_EMBEDDING_MODEL_PATH"; \
    fi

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
