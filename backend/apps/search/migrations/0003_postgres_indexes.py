"""Search indexes that exist only on PostgreSQL: GIN on tsv, GIN trigram on norm_text, HNSW on
embedding (cosine), GIN on skills. No-op on SQLite."""

from django.db import migrations

INDEXES = [
    ("ix_search_doc_tsv", "USING gin (tsv)"),
    ("ix_search_doc_trgm", "USING gin (norm_text gin_trgm_ops)"),
    ("ix_search_doc_embedding", "USING hnsw (embedding vector_cosine_ops)"),
    ("ix_search_doc_skills", "USING gin (skills jsonb_path_ops)"),
]


def create(apps, schema_editor):
    from apps.search.fields import vector_available

    if schema_editor.connection.vendor != "postgresql":
        return
    has_vector = vector_available(schema_editor.connection)
    for name, body in INDEXES:
        if "hnsw" in body and not has_vector:
            continue  # no pgvector: the embedding column is plain text
        schema_editor.execute(f"CREATE INDEX IF NOT EXISTS {name} ON search_document {body}")


def remove(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for name, _ in INDEXES:
        schema_editor.execute(f"DROP INDEX IF EXISTS {name}")


class Migration(migrations.Migration):
    dependencies = [("search", "0002_models")]
    operations = [migrations.RunPython(create, remove)]
