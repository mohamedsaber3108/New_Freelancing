"""
Hybrid retrieval over SearchDocument: full-text + trigram + vector, fused with reciprocal-rank
fusion (RRF). Hard filters run in SQL, before ranking.

PostgreSQL: one SQL statement returns the fused ids and the in-mode total; one query loads the
documents. Two queries in all (plus the cached alias map on a cache miss), whatever the page.
SQLite (tests, local dev): same inputs and same RRF, but text matching is done in Python over the
filtered rows (`_retrieve_python`). That path is for tests and small catalogues; it is not tuned.

shortcut: the PostgreSQL statement was never run against a real server while writing this
(no PostgreSQL in the build host). `tests/test_search_engine.py` has PostgreSQL cases that are
skipped without DATABASE_URL, plus an SQL-shape test that always runs. Run them on PostgreSQL
before turning SEARCH_USE_INDEX on.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from django.db import connection
from django.db.models import Q

from .fields import vector_available
from .models import SearchDocument
from .text import expand_query, trigram_similarity

RRF_K = 60
DEFAULT_LIMIT = 200
TRIGRAM_MIN = 0.3  # spec: pg_trgm similarity >= 0.3
_DEFER = ("body", "norm_text", "tsv", "embedding")
_TSQ_BAD = re.compile(r"[^\w]|_", re.UNICODE)


@dataclass
class Query:
    kind: str
    text: str = ""
    embedding: list[float] | None = None
    min_rating: float | None = None
    max_price: float | None = None
    verification: list[str] = field(default_factory=list)
    availability: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    location: str = ""
    limit: int = DEFAULT_LIMIT


@dataclass
class Result:
    docs: list[SearchDocument]
    total_in_mode: int
    capped: bool
    vector_used: bool = False


# ── filters ──────────────────────────────────────────────────────────────────
def _like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _sql_filters(q: Query) -> tuple[str, dict]:
    where = ["d.kind = %(kind)s", "d.is_visible"]
    params: dict = {"kind": q.kind}
    if q.min_rating:
        where.append("d.rating >= %(min_rating)s")
        params["min_rating"] = q.min_rating
    if q.max_price:
        where.append("(d.price_min IS NULL OR d.price_min <= %(max_price)s)")
        params["max_price"] = q.max_price
    if q.verification:
        where.append("d.verification_level = ANY(%(verification)s)")
        params["verification"] = list(q.verification)
    if q.availability:
        where.append("d.availability = ANY(%(availability)s)")
        params["availability"] = list(q.availability)
    if q.languages:
        where.append("d.languages ?| %(languages)s::text[]")
        params["languages"] = [x.lower() for x in q.languages]
    if q.location:
        where.append("d.location ILIKE %(location)s")
        params["location"] = f"%{_like(q.location)}%"
    return " AND ".join(where), params


def _orm_filters(q: Query):
    qs = SearchDocument.objects.filter(kind=q.kind, is_visible=True)
    if q.min_rating:
        qs = qs.filter(rating__gte=q.min_rating)
    if q.max_price:
        qs = qs.filter(Q(price_min__isnull=True) | Q(price_min__lte=q.max_price))
    if q.verification:
        qs = qs.filter(verification_level__in=q.verification)
    if q.availability:
        qs = qs.filter(availability__in=q.availability)
    if q.location:
        qs = qs.filter(location__icontains=q.location)
    return qs


# ── text pieces shared by both backends ──────────────────────────────────────
def _phrases(tokens: list[str], expansions: list[str]) -> list[list[str]]:
    """Alternative token groups: the user's words, plus each canonical skill name."""
    from .text import search_tokens

    groups = [tokens] if tokens else []
    for name in expansions:
        toks = search_tokens(name)
        if toks and toks not in groups:
            groups.append(toks)
    return groups


def tsquery_text(groups: list[list[str]]) -> str:
    """`to_tsquery('simple', ...)` input: AND inside a group, OR between groups, prefix match."""
    parts = []
    for g in groups:
        words = [_TSQ_BAD.sub("", t) for t in g]
        words = [w for w in words if w]
        if words:
            parts.append("(" + " & ".join(f"{w}:*" for w in words) + ")")
    return " | ".join(parts)


# ── PostgreSQL ───────────────────────────────────────────────────────────────
# SQL below: the text is built from fixed fragments only. Every user value (query text, filters,
# vectors, limits) is a bound %(name)s parameter, so bandit B608 is suppressed on those lines.
def build_pg_sql(q: Query, groups, tokens, with_vector: bool) -> tuple[str, dict]:
    """The single retrieval statement. Returned for tests as well as for execution."""
    where, params = _sql_filters(q)
    limit = q.limit + 1  # one extra row tells the caller the result was cut
    params["limit"] = limit
    ctes, unions = [], []
    tsq = tsquery_text(groups)
    if tsq:
        params["tsq"] = tsq
        tsq_sql = "to_tsquery('simple', %(tsq)s)"
        ctes.append(
            f"fts AS (SELECT d.id, row_number() OVER "  # nosec B608 # noqa: E501
            f"(ORDER BY ts_rank_cd(d.tsv, {tsq_sql}) DESC, d.id) AS rk "
            f"FROM search_document d WHERE d.tsv @@ {tsq_sql} AND {where} LIMIT %(limit)s)"
        )
        unions.append("SELECT id, rk FROM fts")
    if tokens:
        params["qtext"] = " ".join(tokens)
        params["patterns"] = [f"%{_like(t)}%" for t in tokens]
        sim = "word_similarity(%(qtext)s, d.norm_text)"
        ctes.append(
            f"tri AS (SELECT d.id, row_number() OVER (ORDER BY {sim} DESC, d.id) AS rk "  # nosec B608 # noqa: E501
            f"FROM search_document d WHERE ({sim} >= {TRIGRAM_MIN} "
            f"OR d.norm_text LIKE ALL(%(patterns)s::text[])) AND {where} LIMIT %(limit)s)"
        )
        unions.append("SELECT id, rk FROM tri")
    if with_vector and q.embedding:
        params["vec"] = "[" + ",".join(repr(float(x)) for x in q.embedding) + "]"
        ctes.append(
            "vec AS (SELECT d.id, row_number() OVER "  # nosec B608 # noqa: E501
            "(ORDER BY d.embedding <=> %(vec)s::vector) AS rk "
            f"FROM search_document d WHERE d.embedding IS NOT NULL AND {where} "
            "ORDER BY d.embedding <=> %(vec)s::vector LIMIT %(limit)s)"
        )
        unions.append("SELECT id, rk FROM vec")
    params["rrf_k"] = RRF_K
    if unions:
        fused = (
            "fused AS (SELECT id, sum(1.0 / (%(rrf_k)s + rk)) AS rrf FROM ("  # nosec B608 # noqa: E501
            + " UNION ALL ".join(unions)
            + ") u GROUP BY id ORDER BY rrf DESC, id LIMIT %(limit)s)"
        )
    else:  # no text and no vector: browse by rating
        fused = (
            "fused AS (SELECT d.id, 0.0 AS rrf FROM search_document d "  # nosec B608 # noqa: E501
            f"WHERE {where} ORDER BY d.rating DESC NULLS LAST, d.id LIMIT %(limit)s)"
        )
    sql = (
        "WITH "  # nosec B608 # noqa: E501
        + ", ".join([*ctes, fused])
        + ", total AS (SELECT count(*) AS n FROM search_document "  # nosec B608 # noqa: E501
        "WHERE kind = %(kind)s AND is_visible) "
        "SELECT total.n, fused.id FROM total LEFT JOIN fused ON true "
        "ORDER BY fused.rrf DESC NULLS LAST, fused.id"
    )
    return sql, params


def _retrieve_pg(q: Query, groups, tokens) -> Result:
    use_vector = bool(q.embedding) and vector_available(connection)
    sql, params = build_pg_sql(q, groups, tokens, with_vector=use_vector)
    with connection.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    total = rows[0][0] if rows else 0
    ids = [r[1] for r in rows if r[1] is not None]
    capped = len(ids) > q.limit
    ids = ids[: q.limit]
    by_id = SearchDocument.objects.defer(*_DEFER).in_bulk(ids)
    return Result([by_id[i] for i in ids if i in by_id], total, capped, use_vector)


# ── Python fallback (SQLite) ─────────────────────────────────────────────────
def _word_hits(token: str, words: list[str], norm: str) -> float:
    if token in norm:
        return 1.0
    best = max((trigram_similarity(token, w) for w in words), default=0.0)
    return best if best >= TRIGRAM_MIN else 0.0


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _python_languages(docs, languages):
    if not languages:
        return docs
    want = {x.lower() for x in languages}
    return [d for d in docs if want & {str(x).lower() for x in d.languages}]


def _retrieve_python(q: Query, groups, tokens) -> Result:
    base = _orm_filters(q)
    total = SearchDocument.objects.filter(kind=q.kind, is_visible=True).count()
    qs = base.defer("body", "tsv").order_by("-rating", "id")
    docs = _python_languages(list(qs), q.languages)
    use_vec = bool(q.embedding)
    if not groups and not use_vec:
        docs = docs[: q.limit + 1]
        capped = len(docs) > q.limit
        return Result(_strip(docs[: q.limit]), total, capped)
    lex_rank: dict[int, float] = {}
    vec_rank: dict[int, float] = {}
    for d in docs:
        words = d.norm_text.split()
        best = 0.0
        for g in groups:
            hits = [_word_hits(t, words, d.norm_text) for t in g]
            if all(hits):
                best = max(best, sum(hits) / len(hits))
        if best:
            lex_rank[d.id] = best
        if use_vec and d.embedding:
            vec_rank[d.id] = _cosine(q.embedding, d.embedding)
    order = {d.id: i for i, d in enumerate(docs)}
    fused: dict[int, float] = {}
    for scores in (lex_rank, vec_rank):
        ranked = sorted(scores, key=lambda i: (-scores[i], order[i]))
        for rk, i in enumerate(ranked[: q.limit + 1], start=1):
            fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + rk)
    ids = sorted(fused, key=lambda i: (-fused[i], order[i]))
    capped = len(ids) > q.limit
    by_id = {d.id: d for d in docs}
    return Result(_strip([by_id[i] for i in ids[: q.limit]]), total, capped, use_vec)


def _strip(docs):
    for d in docs:  # the Python path loads norm_text and embedding; drop them like the SQL path
        d.norm_text, d.embedding = "", None
    return docs


def retrieve(q: Query) -> Result:
    tokens, expansions = expand_query(q.text)
    groups = _phrases(tokens, expansions)
    if connection.vendor == "postgresql":
        return _retrieve_pg(q, groups, tokens)
    return _retrieve_python(q, groups, tokens)
