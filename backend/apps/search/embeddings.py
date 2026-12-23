"""
Embeddings behind a flag, with a pluggable encoder (Spec 04 task 5).

Off by default (`SEARCH_EMBEDDINGS_ENABLED=false`). With no encoder configured, vector search is
skipped and callers fall back to full-text + trigram; the response then says `mode_fallback`.

Encoder interface: an object with `name: str`, `dimensions: int` and
`encode(texts: list[str], kind: "query" | "passage") -> list[list[float]]`.
Point `SEARCH_EMBEDDING_ENCODER` at a dotted path to a class or factory taking no arguments.

Two encoders ship here:
- `HashingEncoder`: deterministic, no dependencies, for tests and local runs. It is bag-of-words
  hashing, NOT a semantic model; it only proves the plumbing.
- `SentenceTransformerEncoder`: the real model (`intfloat/multilingual-e5-small`). It imports
  `sentence_transformers` lazily and raises EncoderUnavailable when it is not installed. Nothing
  in the repo installs torch; see docs/search-embeddings.md for the plan.
"""

from __future__ import annotations

import hashlib
import logging
import math
import os
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from functools import lru_cache

from django.conf import settings
from django.db import connection
from django.utils.module_loading import import_string

from .fields import EMBEDDING_DIMENSIONS, vector_available
from .text import search_tokens

logger = logging.getLogger("usam")

QUERY_BUDGET_MS = 150
BATCH = 64
_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="search-embed")


class EncoderUnavailable(RuntimeError):
    pass


class HashingEncoder:
    """Deterministic test encoder: hashed token counts, L2-normalised. Not semantic."""

    name = "hashing-test-v1"
    dimensions = EMBEDDING_DIMENSIONS

    def encode(self, texts, kind="passage"):
        out = []
        for text in texts:
            vec = [0.0] * self.dimensions
            for tok in search_tokens(text):
                h = int.from_bytes(hashlib.sha256(tok.encode()).digest()[:8], "big")
                vec[h % self.dimensions] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


class SentenceTransformerEncoder:
    """intfloat/multilingual-e5-small, 384 dims, CPU. Needs `sentence-transformers` installed."""

    name = "intfloat/multilingual-e5-small"
    dimensions = EMBEDDING_DIMENSIONS

    def __init__(self):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EncoderUnavailable("sentence-transformers is not installed") from exc
        path = getattr(settings, "SEARCH_EMBEDDING_MODEL_PATH", "")
        if path:
            # Baked into the image at build time: load from disk only, never the network.
            if not os.path.isdir(path):
                raise EncoderUnavailable(f"embedding model folder not found: {path}")
            self._model = SentenceTransformer(path, local_files_only=True)
        else:
            self._model = SentenceTransformer(self.name)

    def encode(self, texts, kind="passage"):
        prefix = "query: " if kind == "query" else "passage: "  # e5 expects these prefixes
        vectors = self._model.encode(
            [prefix + t for t in texts], normalize_embeddings=True, batch_size=BATCH
        )
        return [list(map(float, v)) for v in vectors]


def enabled() -> bool:
    from apps.core import flags

    return flags.is_on("search.embeddings")


@lru_cache(maxsize=4)
def _load(path: str):
    return import_string(path)()


def get_encoder():
    """The configured encoder, or None (flag off, nothing configured, or it failed to load)."""
    path = getattr(settings, "SEARCH_EMBEDDING_ENCODER", "")
    if not enabled() or not path:
        return None
    try:
        return _load(path)
    except Exception:  # noqa: BLE001 - a broken model must never break search
        logger.warning("search.embedding_encoder_unavailable", extra={"encoder": path})
        return None


def embed_query(text: str, budget_ms: int = QUERY_BUDGET_MS):
    """Query vector within the time budget, or None (no encoder, empty text, too slow, error)."""
    encoder = get_encoder()
    if encoder is None or not text.strip():
        return None
    future = _pool.submit(encoder.encode, [text], "query")
    try:
        return future.result(timeout=budget_ms / 1000)[0]
    except FutureTimeout:
        logger.warning("search.embed_query_timeout", extra={"budget_ms": budget_ms})
    except Exception:  # noqa: BLE001
        logger.warning("search.embed_query_failed")
    return None


def embed_pending(limit: int = 1000) -> dict:
    """Fill embeddings for visible documents that have none. Used by the bulk engine."""
    from .models import SearchDocument

    encoder = get_encoder()
    if encoder is None:
        return {"skipped": "no encoder configured", "embedded": 0}
    docs = list(
        SearchDocument.objects.filter(is_visible=True, embedding__isnull=True)
        .only("id", "title", "body")
        .order_by("id")[:limit]
    )
    done = 0
    for i in range(0, len(docs), BATCH):
        chunk = docs[i : i + BATCH]
        vectors = encoder.encode([f"{d.title}. {d.body}"[:2000] for d in chunk], "passage")
        for d, vec in zip(chunk, vectors):
            d.embedding, d.embedding_model = vec, encoder.name
        if vector_available(connection):  # explicit ::vector cast, no CASE expression
            with connection.cursor() as cur:
                cur.executemany(
                    "UPDATE search_document SET embedding = %s::vector, embedding_model = %s "
                    "WHERE id = %s",
                    [
                        (
                            SearchDocument._meta.get_field("embedding").get_prep_value(d.embedding),
                            d.embedding_model,
                            d.id,
                        )
                        for d in chunk
                    ],
                )
        else:
            SearchDocument.objects.bulk_update(chunk, ["embedding", "embedding_model"])
        done += len(chunk)
    return {"embedded": done, "model": encoder.name}


def health() -> dict:
    """For a health endpoint: is semantic search available, and how much is embedded.

    `state`: "off" (flag off, no query run), "no_encoder" (on, but no encoder could be loaded:
    search falls back to keywords), "partial" (some visible documents have no vector yet) or "ok".
    """
    from .models import SearchDocument

    if not enabled():
        return {"enabled": False, "state": "off", "encoder": None, "documents": 0, "embedded": 0}
    encoder = get_encoder()
    visible = SearchDocument.objects.filter(is_visible=True)
    documents = visible.count()
    embedded = visible.filter(embedding__isnull=False).count()
    if encoder is None:
        state = "no_encoder"
    elif embedded < documents:
        state = "partial"
    else:
        state = "ok"
    return {
        "enabled": True,
        "state": state,
        "encoder": getattr(encoder, "name", None),
        "documents": documents,
        "embedded": embedded,
    }
