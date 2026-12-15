"""Redis/locmem cache for anonymous public catalog list GETs.

Cached value = the response payload (before the envelope renderer). Entries are keyed by a
catalog "version"; any save/delete of a catalog model bumps the version, so the next read
rebuilds. Authenticated requests are never cached (payloads could depend on the user).
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid

from django.conf import settings
from django.core.cache import cache
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models.signals import post_delete, post_save
from rest_framework.response import Response

logger = logging.getLogger(__name__)

VERSION_KEY = "catalog:version"
# app_label.ModelName of every model whose rows appear in a cached catalog list.
CATALOG_MODELS = (
    "marketplace.Service",
    "marketplace.ServicePackage",
    "marketplace.ServiceCategory",
    "marketplace.Solution",
    "marketplace.SolutionRole",
    "marketplace.Team",
    "marketplace.TeamMember",
    "talent.Provider",
    "talent.ProviderSkill",
    "skills.Skill",
    "accounts.User",  # a suspended owner hides their provider listing
)


def _version() -> str:
    version = cache.get(VERSION_KEY)
    if version is None:
        version = uuid.uuid4().hex
        cache.set(VERSION_KEY, version, None)
    return version


def invalidate_catalog(**_kwargs) -> None:
    # A cache outage must never break a save. Stale entries then expire within the TTL.
    try:
        cache.set(VERSION_KEY, uuid.uuid4().hex, None)
    except Exception:  # noqa: BLE001 - any cache backend error
        logger.warning("catalog cache invalidation failed", exc_info=True)


def connect_signals() -> None:
    from django.apps import apps

    for label in CATALOG_MODELS:
        model = apps.get_model(label)
        for signal in (post_save, post_delete):
            signal.connect(
                invalidate_catalog,
                sender=model,
                dispatch_uid=f"catalog-cache-{label}-{signal.__class__.__name__}-{id(signal)}",
            )


class CachedCatalogListMixin:
    """Add to a public list view (before the generic view in the MRO)."""

    def list(self, request, *args, **kwargs):
        ttl = getattr(settings, "CATALOG_CACHE_TTL", 0)
        if not ttl or request.method != "GET" or request.user.is_authenticated:
            return super().list(request, *args, **kwargs)
        digest = hashlib.sha256(request.get_full_path().encode()).hexdigest()
        try:
            key = f"catalog:{_version()}:{self.__class__.__name__}:{digest}"
            data = cache.get(key)
        except Exception:  # noqa: BLE001 - cache down: serve straight from the database
            logger.warning("catalog cache read failed", exc_info=True)
            return super().list(request, *args, **kwargs)
        if data is None:
            response = super().list(request, *args, **kwargs)
            if response.status_code != 200:
                return response
            data = json.loads(json.dumps(response.data, cls=DjangoJSONEncoder))
            try:
                cache.set(key, data, ttl)
            except Exception:  # noqa: BLE001
                logger.warning("catalog cache write failed", exc_info=True)
        response = Response(data)
        # Edge/SSR caches may hold it for the TTL; browsers always revalidate.
        response["Cache-Control"] = f"public, max-age=0, s-maxage={ttl}"
        return response
