"""
Index-backed search for `apps.discovery.search` (Spec 04 task 8).

`indexed_items()` returns the same list of discovery item dicts the live code builds, in the same
shape and key order, so the response of `search.search()` does not change. It reads documents
only: no ORM traversal per result.
"""

from __future__ import annotations

import hashlib
import logging
import uuid as uuid_lib

from django.conf import settings

from apps.discovery import matching

from . import embeddings, ranking, retrieval
from .models import DocKind, SearchDocument, SearchEvent, SearchEventKind

logger = logging.getLogger("usam")

KIND_FOR_MODE = {
    "talent": DocKind.PROVIDER,
    "services": DocKind.SERVICE,
    "solutions": DocKind.SOLUTION,
    "teams": DocKind.TEAM,
    "experts": DocKind.EXPERT,
}
_MIN_TALENT_SCORE = 5  # same cut-off as matching.rank_providers
_NO_RATING_FILTER = ("solutions",)


def enabled() -> bool:
    return bool(getattr(settings, "SEARCH_USE_INDEX", False))


def has_documents(mode: str) -> bool:
    """False until the index is built for this kind: the caller then uses the live path."""
    return SearchDocument.objects.filter(kind=KIND_FOR_MODE[mode]).exists()


def _query(mode: str, filters: dict, limit: int, embedding) -> retrieval.Query:
    return retrieval.Query(
        kind=KIND_FOR_MODE[mode],
        text=filters.get("query") or "",
        embedding=embedding,
        min_rating=None if mode in _NO_RATING_FILTER else filters.get("minRating"),
        max_price=filters.get("maxPrice"),
        verification=filters.get("verification") or [],
        availability=filters.get("availability") or [],
        languages=filters.get("languages") or [],
        location=filters.get("location") or "",
        limit=limit,
    )


def indexed_items(mode, filters, query_tokens, brief, limit, text_score, subject=None):
    """-> (items, total_in_mode, capped, meta). `meta` has rankingVersion and mode_fallback."""
    config = ranking.resolve(subject)
    wants_semantic = bool(filters.get("semantic"))
    embedding = embeddings.embed_query(filters.get("query") or "") if wants_semantic else None
    result = retrieval.retrieve(_query(mode, filters, limit, embedding))
    items = []
    for doc in result.docs:
        card = doc.card
        if mode == "talent":
            ranked = matching.rank_from_features(doc.features, brief, config)
            if ranked.score < _MIN_TALENT_SCORE:
                continue
            card["matchScore"] = ranked.score
            card["matchReasons"] = ranked.reasons
            card["compare"]["risk"] = ranked.risk_level
        elif mode == "services":
            card["matchScore"], card["matchReasons"] = text_score(query_tokens)
        else:
            card["matchScore"] = text_score(query_tokens)[0]
        items.append(card)
    if mode == "talent":
        items.sort(key=lambda c: c["matchScore"], reverse=True)
    meta = {
        "rankingVersion": config.version,
        "mode_fallback": wants_semantic and not result.vector_used,
        "semantic": wants_semantic,
    }
    return items, result.total_in_mode, result.capped, meta


def log_impressions(mode, filters, items, ranking_version, offset=0, user=None) -> str:
    """One impression row per shown item in the top 10 (only when SEARCH_LOG_EVENTS is on)."""
    query_id = str(uuid_lib.uuid4())
    if not getattr(settings, "SEARCH_LOG_EVENTS", False) or not items or offset >= 10:
        return query_id
    qhash = hashlib.sha256((filters.get("query") or "").encode()).hexdigest()
    SearchEvent.objects.bulk_create(
        SearchEvent(
            query_id=query_id,
            kind=SearchEventKind.IMPRESSION,
            mode=mode,
            entity_uuid=item["id"],
            position=pos,
            ranking_version=ranking_version,
            query_hash=qhash,
            user=user if getattr(user, "is_authenticated", False) else None,
        )
        for pos, item in enumerate(items, start=offset)
        if pos < 10
    )
    return query_id
