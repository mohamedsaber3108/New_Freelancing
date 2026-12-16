"""Text normalisation and skill-alias expansion shared by the indexer and the query side.

Builds on `apps.discovery.textnorm.normalize` (alef/yeh/hamza/taa-marbuta/diacritics/digits) and
adds the Egyptian-spelling rules the spec asks for: Persian/Egyptian letter forms, repeated Arabic
letters ("ووردبريس" == "وردبريس") and the Arabic definite article "ال".

Index and query MUST both go through `normalize_text` / `search_tokens`, or matches are lost.
"""

from __future__ import annotations

import re

from django.core.cache import cache

from apps.discovery.textnorm import normalize

_EXTRA = str.maketrans({"ڤ": "ف", "پ": "ب", "چ": "ج", "گ": "ج", "ڨ": "ق"})
_ARABIC_RUN = re.compile(r"([\u0621-\u064a])\1+")
_WORD = re.compile(r"[\w]+", re.UNICODE)
_ALIAS_CACHE_KEY = "search:alias-map:v1"
_ALIAS_CACHE_TTL = 60


def _strip_article(token: str) -> str:
    # Keep short words whole ("الف", "الي"); only strip when a real stem of 3+ letters remains.
    return token[2:] if token.startswith("ال") and len(token) >= 5 else token


def search_tokens(text) -> list[str]:
    """Normalised word tokens, Arabic spelling folded, article stripped."""
    norm = _ARABIC_RUN.sub(r"\1", normalize(text).translate(_EXTRA))
    return [_strip_article(t) for t in _WORD.findall(norm)]


def normalize_text(*parts) -> str:
    """One searchable string from several fields (the `norm_text` column)."""
    return " ".join(t for p in parts if p for t in search_tokens(p))


# ── trigram similarity (SQLite fallback; PostgreSQL uses pg_trgm) ─────────────
def _trigrams(word: str) -> set[str]:
    padded = f"  {word} "
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


def trigram_similarity(a: str, b: str) -> float:
    """pg_trgm `similarity()` for two single words."""
    ta, tb = _trigrams(a), _trigrams(b)
    union = ta | tb
    return len(ta & tb) / len(union) if union else 0.0


# ── skill aliases ────────────────────────────────────────────────────────────
def alias_map() -> dict[str, str]:
    """normalised alias or skill name -> canonical skill name. Cached 60 s (one query on a miss)."""
    cached = cache.get(_ALIAS_CACHE_KEY)
    if cached is not None:
        return cached
    from apps.skills.models import Skill, SkillAlias

    mapping: dict[str, str] = {}
    for name in Skill.objects.values_list("name", flat=True):
        mapping[normalize_text(name)] = name
    for alias, name in SkillAlias.objects.values_list("alias", "skill__name"):
        mapping[normalize_text(alias)] = name
    cache.set(_ALIAS_CACHE_KEY, mapping, _ALIAS_CACHE_TTL)
    return mapping


def clear_alias_cache() -> None:
    cache.delete(_ALIAS_CACHE_KEY)


def expand_query(query) -> tuple[list[str], list[str]]:
    """(query tokens, canonical skill names the query refers to).

    "ووردبريس", "wordpress" and "WP" (when registered as aliases) all return the canonical
    skill name; its tokens are searched alongside the user's own words.
    """
    tokens = search_tokens(query)
    if not tokens:
        return [], []
    mapping = alias_map()
    found: list[str] = []
    # The whole phrase first, then each single token ("wp site" -> WordPress).
    for candidate in [" ".join(tokens), *tokens]:
        name = mapping.get(candidate)
        if name and name not in found:
            found.append(name)
    return tokens, found
