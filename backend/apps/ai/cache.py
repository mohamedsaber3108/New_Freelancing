"""Result cache. Key = sha256(engine | prompt version | model | normalised input). A hit costs 0."""

from __future__ import annotations

import hashlib
import json
import logging

from django.core.cache import cache

logger = logging.getLogger("usam")


def key(engine: str, prompt_version: str, model: str, normalised_input: str) -> str:
    raw = "|".join([engine, prompt_version, model, normalised_input])
    return "ai:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def normalise(payload) -> str:
    """Stable text for a payload: sorted keys, collapsed whitespace in strings."""

    def clean(v):
        if isinstance(v, str):
            return " ".join(v.split())
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, list):
            return [clean(x) for x in v]
        return v

    return json.dumps(clean(payload), sort_keys=True, ensure_ascii=False, default=str)


def get(k: str):
    try:
        return cache.get(k)
    except Exception:  # noqa: BLE001 - a cache outage is a miss, never an error
        logger.warning("ai cache read failed")
        return None


def set(k: str, value, ttl_s: int) -> None:  # noqa: A001
    if ttl_s <= 0:
        return
    try:
        cache.set(k, value, ttl_s)
    except Exception:  # noqa: BLE001
        logger.warning("ai cache write failed")
