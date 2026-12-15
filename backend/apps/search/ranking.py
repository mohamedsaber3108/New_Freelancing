"""
Which ranking weights apply to a request (Spec 04 req 4.2 and 7.2).

- The built-in `matching.WEIGHTS` are version "v1" when no RankingConfig row exists.
- Otherwise the row with status `active` applies.
- With `SEARCH_AB_ENABLED` and a `challenger` row with traffic_pct > 0, that share of subjects
  (stable hash of the caller id) gets the challenger. Off by default.

Weights are never changed by code. Staff edit rows in admin; the nightly job only reports.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from apps.discovery import matching

from .models import RankingConfig, RankingStatus

_CACHE_KEY = "search:ranking-configs:v1"
_CACHE_TTL = 60
DEFAULT_VERSION = "v1"


@dataclass(frozen=True)
class ActiveConfig:
    version: str
    weights: dict


def _load() -> dict:
    cached = cache.get(_CACHE_KEY)
    if cached is not None:
        return cached
    rows = RankingConfig.objects.filter(
        status__in=[RankingStatus.ACTIVE, RankingStatus.CHALLENGER]
    ).values("version", "weights", "status", "traffic_pct")
    data: dict = {"active": None, "challenger": None}
    for r in rows:
        data[r["status"]] = r
    cache.set(_CACHE_KEY, data, _CACHE_TTL)
    return data


def clear_cache() -> None:
    cache.delete(_CACHE_KEY)


def bucket(subject: str, version: str) -> int:
    """Stable 0..99 bucket for (subject, challenger version)."""
    digest = hashlib.sha256(f"{subject}:{version}".encode()).hexdigest()
    return int(digest[:8], 16) % 100


def resolve(subject: str | None = None) -> ActiveConfig:
    data = _load()
    active = data["active"]
    base = (
        ActiveConfig(active["version"], active["weights"])
        if active
        else ActiveConfig(DEFAULT_VERSION, dict(matching.WEIGHTS))
    )
    challenger = data["challenger"]
    if (
        getattr(settings, "SEARCH_AB_ENABLED", False)
        and challenger
        and challenger["traffic_pct"] > 0
        and subject
        and bucket(subject, challenger["version"]) < challenger["traffic_pct"]
    ):
        return ActiveConfig(challenger["version"], challenger["weights"])
    return base
