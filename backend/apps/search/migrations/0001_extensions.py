"""Enable the PostgreSQL extensions search needs: pgvector, pg_trgm, unaccent.

No-op on SQLite (tests, local dev). Needs a database role allowed to create extensions. With the
`pgvector/pgvector:pg16` image all three are created. On a plain postgres image pgvector is
missing: the migration warns and goes on (vector search stays off); pg_trgm and unaccent are
required. Reverse does
nothing on purpose: dropping an extension would drop every column that uses it.
"""

import logging

from django.db import migrations

logger = logging.getLogger("usam")


def enable(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cur:
        cur.execute("SELECT name FROM pg_available_extensions")
        available = {row[0] for row in cur.fetchall()}
    for ext in ("vector", "pg_trgm", "unaccent"):
        if ext in available:
            schema_editor.execute(f"CREATE EXTENSION IF NOT EXISTS {ext}")
        elif ext == "vector":
            # Plain postgres image: keep migrating, vector search stays off (see fields.py).
            logger.warning("pgvector is not installed; semantic search is unavailable")
        else:
            raise RuntimeError(f"PostgreSQL extension {ext} is not available")


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.RunPython(enable, migrations.RunPython.noop)]
