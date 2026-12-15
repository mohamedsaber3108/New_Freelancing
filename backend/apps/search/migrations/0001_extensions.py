"""Enable the PostgreSQL extensions search needs: pgvector, pg_trgm, unaccent.

No-op on SQLite (tests, local dev). Needs the `pgvector/pgvector:pg16` image (or any server with
the vector extension installed) and a database role allowed to create extensions. Reverse does
nothing on purpose: dropping an extension would drop every column that uses it.
"""

from django.db import migrations


def enable(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for ext in ("vector", "pg_trgm", "unaccent"):
        schema_editor.execute(f"CREATE EXTENSION IF NOT EXISTS {ext}")


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.RunPython(enable, migrations.RunPython.noop)]
