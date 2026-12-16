"""
Indexer: keeps one SearchDocument per searchable entity.

`index_entity` is what the `search.index_entity` engine calls for one outbox event.
`reindex` rebuilds a kind in batches of 500 (`manage.py reindex_search`). Both skip rows whose
content hash is unchanged. A changed row loses its embedding so the embedding engine refills it.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator

from django.db import connection, transaction
from django.utils import timezone

from . import builders, facets
from .models import SearchDocument

logger = logging.getLogger("usam")

BATCH = 500
KINDS = tuple(builders.MODELS)
_DOC_FIELDS = (
    "is_visible title body norm_text skills industries price_min price_max currency rating "
    "reviews_count verification_level availability languages location available_from "
    "capacity_hours features card content_hash"
).split()


def _queryset(kind: str):
    model = builders.MODELS[kind]
    return model.objects.prefetch_related(*builders.PREFETCH[kind])


def _fill_tsv(ids: list[int]) -> None:
    """PostgreSQL only: tsvector from the already-normalised text ('simple' config)."""
    if connection.vendor != "postgresql" or not ids:
        return
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE search_document SET tsv = to_tsvector('simple', norm_text) WHERE id = ANY(%s)",
            [ids],
        )


def upsert_documents(kind: str, entities: Iterable) -> dict:
    """Build and write documents for `entities` (one kind). Returns counts."""
    build = builders.BUILDERS[kind]
    built = {e.uuid: build(e) for e in entities}
    if not built:
        return {"created": 0, "updated": 0, "unchanged": 0}
    existing = {
        d.entity_uuid: d for d in SearchDocument.objects.filter(kind=kind, entity_uuid__in=built)
    }
    create, update, unchanged = [], [], 0
    for uid, fields in built.items():
        doc = existing.get(uid)
        if doc is None:
            create.append(SearchDocument(**fields))
        elif doc.content_hash == fields["content_hash"]:
            unchanged += 1
        else:
            for name in _DOC_FIELDS:
                setattr(doc, name, fields[name])
            doc.embedding = None
            doc.embedding_model = ""
            doc.indexed_at = timezone.now()
            update.append(doc)
    with transaction.atomic():
        if create:
            SearchDocument.objects.bulk_create(create, batch_size=BATCH)
        if update:
            SearchDocument.objects.bulk_update(
                update,
                [*_DOC_FIELDS, "embedding", "embedding_model", "indexed_at"],
                batch_size=BATCH,
            )
        if create or update:
            ids = list(
                SearchDocument.objects.filter(
                    kind=kind, entity_uuid__in=[d.entity_uuid for d in (*create, *update)]
                ).values_list("id", flat=True)
            )
            _fill_tsv(ids)
            facets.invalidate()
    return {"created": len(create), "updated": len(update), "unchanged": unchanged}


def delete_document(kind: str, entity_uuid) -> int:
    removed = SearchDocument.objects.filter(kind=kind, entity_uuid=entity_uuid).delete()[0]
    if removed:
        facets.invalidate()
    return removed


def index_entity(kind: str, entity_uuid) -> str:
    """Re-index one entity (and what embeds it). Returns what happened."""
    entity = _queryset(kind).filter(uuid=entity_uuid).first()
    if entity is None:
        return "deleted" if delete_document(kind, entity_uuid) else "missing"
    counts = upsert_documents(kind, [entity])
    if kind == "provider":
        # Service and expert cards embed the provider name and visibility.
        for dep in ("service", "expert"):
            upsert_documents(dep, _queryset(dep).filter(provider=entity))
    return "indexed" if counts["created"] or counts["updated"] else "unchanged"


def _batches(qs, size: int) -> Iterator[list]:
    batch: list = []
    for obj in qs.iterator(chunk_size=size):
        batch.append(obj)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def reindex(kind: str | None = None, batch_size: int = BATCH) -> dict:
    """Full rebuild in batches. Also removes documents whose entity no longer exists."""
    totals = {"created": 0, "updated": 0, "unchanged": 0, "removed": 0}
    for k in [kind] if kind else KINDS:
        if k not in builders.MODELS:
            raise ValueError(f"unknown kind {k!r}; use one of {KINDS}")
        for entities in _batches(_queryset(k), batch_size):
            for name, n in upsert_documents(k, entities).items():
                totals[name] += n
        live = set(builders.MODELS[k].objects.values_list("uuid", flat=True))
        stale = [
            u
            for u in SearchDocument.objects.filter(kind=k, is_seed=False).values_list(
                "entity_uuid", flat=True
            )
            if u not in live
        ]
        for i in range(0, len(stale), batch_size):
            totals["removed"] += SearchDocument.objects.filter(
                kind=k, entity_uuid__in=stale[i : i + batch_size]
            ).delete()[0]
        if stale:
            facets.invalidate()
    return totals
