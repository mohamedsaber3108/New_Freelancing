"""
Facet counts for indexed search, computed in SQL (Spec 04 requirement 5.3).

`facet_counts()` counts the facet values of the result items with one GROUP BY statement over the
index (`search_document.card -> facets`), instead of looping over every item in Python. The answer
is cached for `SEARCH_FACET_CACHE_SECONDS` (default 60) per filter hash, and the cache is dropped
at once when the index changes (`invalidate()` is called by the indexer), so a facet count never
outlives the documents it counted.

Same output and same order as the Python `apps.discovery.search._facets` used on the live path:
highest count first, then value A to Z; skills, industries and languages keep the top 10, countries
keep all.

shortcut: the PostgreSQL statement was written without a PostgreSQL server on the build host (see
the note in retrieval.py); `tests/test_search_facets.py` runs the SQLite statement for real and
checks the PostgreSQL text, and has a PostgreSQL case that is skipped without DATABASE_URL.
Upgrade: run that case on the real server before turning SEARCH_USE_INDEX on.
"""

from __future__ import annotations

import hashlib
import json
import uuid as uuid_lib

from django.conf import settings
from django.core.cache import cache
from django.db import connection

TOP = 10
LIST_FACETS = ("skills", "industries", "languages")
_GEN_KEY = "search:facets:gen"
_SQLITE_CHUNK = 500  # SQLite caps the number of bound parameters
_IGNORED_FILTERS = ("page", "pageSize", "sort")


def ttl() -> int:
    return int(getattr(settings, "SEARCH_FACET_CACHE_SECONDS", 60))


def _generation() -> int:
    return cache.get(_GEN_KEY, 0)


def invalidate() -> None:
    """Drop every cached facet answer (the index changed). Cheap: one counter."""
    try:
        cache.incr(_GEN_KEY)
    except ValueError:
        cache.set(_GEN_KEY, 1, None)


def filter_hash(mode: str, filters: dict, ranking_version) -> str:
    """Stable hash of what decides the item set. Page, page size and sort do not change it."""
    relevant = {
        k: v for k, v in filters.items() if k not in _IGNORED_FILTERS and not k.startswith("_")
    }
    raw = json.dumps([mode, relevant, ranking_version], sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def sql_postgres() -> str:
    """One statement, four GROUP BYs. `%s` order: kind, uuid[] (repeated per branch)."""
    parts = []
    for name in LIST_FACETS:
        path = "{facets," + name + "}"
        parts.append(
            f"SELECT '{name}' AS facet, v AS value, COUNT(*) AS n FROM search_document d "  # nosec B608 # noqa: E501
            "CROSS JOIN LATERAL jsonb_array_elements_text("
            f"CASE WHEN jsonb_typeof(d.card #> '{path}') = 'array' "
            f"THEN d.card #> '{path}' ELSE '[]'::jsonb END) AS v "
            "WHERE d.kind = %s AND d.entity_uuid = ANY(%s::uuid[]) GROUP BY v"
        )
    parts.append(
        "SELECT 'countries' AS facet, d.card #>> '{facets,country}' AS value, COUNT(*) AS n "
        "FROM search_document d WHERE d.kind = %s AND d.entity_uuid = ANY(%s::uuid[]) "
        "AND COALESCE(d.card #>> '{facets,country}', '') <> '' GROUP BY 2"
    )
    return " UNION ALL ".join(parts)


def sql_sqlite(n_ids: int) -> str:
    """Same statement for SQLite. Only constants (facet names) and `%s` marks are formatted in;
    every value is a bound parameter (bandit B608 is a false positive here)."""
    marks = ",".join(["%s"] * n_ids)
    where = f"d.kind = %s AND d.entity_uuid IN ({marks})"
    parts = [
        f"SELECT '{name}' AS facet, j.value AS value, COUNT(*) AS n "  # nosec B608
        f"FROM search_document d, json_each(d.card, '$.facets.{name}') j "
        f"WHERE {where} GROUP BY j.value"
        for name in LIST_FACETS
    ]
    parts.append(
        "SELECT 'countries' AS facet, json_extract(d.card, '$.facets.country') AS value, "
        f"COUNT(*) AS n FROM search_document d WHERE {where} "  # nosec B608
        "AND COALESCE(json_extract(d.card, '$.facets.country'), '') <> '' GROUP BY 2"
    )
    return " UNION ALL ".join(parts)


def _rows(kind: str, ids: list[str]) -> list[tuple]:
    with connection.cursor() as cur:
        if connection.vendor == "postgresql":
            cur.execute(sql_postgres(), [kind, ids] * 4)
            return cur.fetchall()
        rows: list[tuple] = []
        for i in range(0, len(ids), _SQLITE_CHUNK):
            chunk = [uuid_lib.UUID(x).hex for x in ids[i : i + _SQLITE_CHUNK]]
            cur.execute(sql_sqlite(len(chunk)), ([kind, *chunk]) * 4)
            rows.extend(cur.fetchall())
        return rows


def _shape(rows: list[tuple]) -> dict:
    merged: dict[str, dict[str, int]] = {n: {} for n in (*LIST_FACETS, "countries")}
    for facet, value, n in rows:
        if value is None:
            continue
        merged[facet][value] = merged[facet].get(value, 0) + int(n)

    def ordered(counts: dict[str, int]) -> list[dict]:
        return [
            {"value": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: (-x[1], x[0]))
        ]

    out = {name: ordered(merged[name])[:TOP] for name in LIST_FACETS}
    out["countries"] = ordered(merged["countries"])
    return out


def count_in_sql(kind: str, ids: list[str]) -> dict:
    if not ids:
        return _shape([])
    return _shape(_rows(kind, ids))


def facet_counts(mode: str, kind: str, filters: dict, items: list[dict], ranking_version) -> dict:
    """Facet counts for `items` (the final, filtered result list), cached per filter hash."""
    seconds = ttl()
    key = None
    if seconds > 0:
        key = f"search:facets:{_generation()}:{filter_hash(mode, filters, ranking_version)}"
        hit = cache.get(key)
        if hit is not None:
            return hit
    out = count_in_sql(kind, [str(i["id"]) for i in items])
    if key:
        cache.set(key, out, seconds)
    return out
