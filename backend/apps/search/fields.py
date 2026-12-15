"""Columns that are native on PostgreSQL and plain text on SQLite (tests, local dev).

`apps.search` avoids `django.contrib.postgres` and the `pgvector` Python package so the same
models, migrations and tests run on SQLite. On PostgreSQL the columns get the real types, so the
GIN / HNSW indexes created by migration 0002 work.
"""

from __future__ import annotations

import json

from django.db import models

EMBEDDING_DIMENSIONS = 384  # intfloat/multilingual-e5-small


def vector_available(connection) -> bool:
    """True when the connected PostgreSQL has the `vector` extension (pgvector).

    Without it the embedding column is plain text and vector search is skipped, so a database
    on a plain postgres image still migrates and keyword search still works. Only a positive
    answer is cached, so the answer is right after the extension migration creates it.
    """
    if connection.vendor != "postgresql":
        return False
    if getattr(connection, "_usam_vector", False):
        return True
    with connection.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        found = cur.fetchone() is not None
    connection._usam_vector = found
    return found


class TsvField(models.Field):
    """`tsvector` on PostgreSQL. Filled by the indexer with `to_tsvector('simple', norm_text)`."""

    def db_type(self, connection):
        return "tsvector" if connection.vendor == "postgresql" else "text"

    def get_prep_value(self, value):
        return value  # never written from Python; the indexer runs an UPDATE on PostgreSQL


class EmbeddingField(models.Field):
    """`vector(N)` on PostgreSQL with pgvector, JSON text otherwise. Python value: list[float]."""

    def __init__(self, *args, dimensions: int = EMBEDDING_DIMENSIONS, **kwargs):
        self.dimensions = dimensions
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs["dimensions"] = self.dimensions
        return name, path, args, kwargs

    def db_type(self, connection):
        return f"vector({self.dimensions})" if vector_available(connection) else "text"

    def get_prep_value(self, value):
        if value is None:
            return None
        if len(value) != self.dimensions:
            raise ValueError(f"embedding must have {self.dimensions} values, got {len(value)}")
        return "[" + ",".join(repr(float(v)) for v in value) + "]"

    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        if isinstance(value, str):
            return json.loads(value)
        return list(value)
