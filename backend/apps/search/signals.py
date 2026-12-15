"""
Source-entity changes -> outbox event `search.entity_changed` -> engine `search.index_entity`.

Off unless `SEARCH_INDEXING_ENABLED` is true, so the default behaviour (and the query count of
every save) is unchanged until the index is switched on. The event is written in the same
transaction as the change; the outbox publishes it (sweeper every 10 s), the engine re-indexes.
"""

from __future__ import annotations

from django.conf import settings
from django.db.models.signals import post_delete, post_save

from apps.core.events import emit

# model label -> (kind of the document to re-index, path from the instance to the root entity)
WATCHED = {
    "talent.Provider": ("provider", None),
    "talent.ProviderSkill": ("provider", "provider"),
    "talent.SkillEvidence": ("provider", "provider_skill.provider"),
    "marketplace.Service": ("service", None),
    "marketplace.ServicePackage": ("service", "service"),
    "marketplace.Solution": ("solution", None),
    "marketplace.SolutionRole": ("solution", "solution"),
    "marketplace.Team": ("team", None),
    "marketplace.TeamMember": ("team", "team"),
    "marketplace.Expert": ("expert", None),
    "marketplace.ConsultationType": ("expert", "expert"),
    "engagement.ClientRequest": ("request", None),
}


def _root(instance, path):
    obj = instance
    for part in (path or "").split("."):
        if part:
            obj = getattr(obj, part, None)
            if obj is None:
                return None
    return obj


def _on_change(sender, instance, **kwargs):
    if not getattr(settings, "SEARCH_INDEXING_ENABLED", False) or kwargs.get("raw"):
        return
    kind, path = WATCHED[sender._meta.label]
    root = _root(instance, path)
    if root is None:
        return
    emit("search.entity_changed", kind, str(root.uuid), {"source": sender._meta.label})


def connect_all() -> None:
    from django.apps import apps

    for label in WATCHED:
        model = apps.get_model(label)
        uid = f"search-index-{label}"
        post_save.connect(_on_change, sender=model, dispatch_uid=f"{uid}-save")
        post_delete.connect(_on_change, sender=model, dispatch_uid=f"{uid}-delete")
