"""
Saved searches and alerts (Spec 10 task 5).

A provider saves a search over open requests: words, skills and a minimum budget. When a request
opens, engine `alerts.match_new` checks every active saved search. A strong match (score at or
above STRONG_SCORE) on an "instant" search sends one notification at once. Every other match
waits as a hit and goes out in one digest notification per user (engine `alerts.send_digest`,
daily). Off unless `FREELANCER_ALERTS_ENABLED` is set; no request event is emitted before that.

shortcut: every active saved search is read and checked for each new request. Fine for hundreds of
searches; move the check into the search index when there are tens of thousands.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.db.models.signals import post_save, pre_save
from django.utils import timezone

from apps.core.events import emit
from apps.engine import subscriptions
from apps.engine.registry import register

from . import freelancer_opportunities as opp
from .models import SavedSearch, SavedSearchHit

logger = logging.getLogger("usam")

STRONG_SCORE = 70
MAX_SEARCHES_PER_USER = 20
subscriptions.SUBSCRIPTIONS.setdefault("request.published", ["alerts.match_new"])
_OPEN = ("matching", "quoted")  # RequestStatus values a provider may answer


# ── signal: a request becomes open ────────────────────────────────────────────────────────
def _remember_status(sender, instance, **kwargs):
    if not getattr(settings, "FREELANCER_ALERTS_ENABLED", False):
        return
    old = sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    instance._status_before = old


def _announce(sender, instance, created, **kwargs):
    if not getattr(settings, "FREELANCER_ALERTS_ENABLED", False) or kwargs.get("raw"):
        return
    if instance.status in _OPEN and getattr(instance, "_status_before", None) not in _OPEN:
        emit("request.published", "request", str(instance.uuid), {})


def connect() -> None:
    from apps.engagement.models import ClientRequest

    pre_save.connect(_remember_status, sender=ClientRequest, dispatch_uid="alerts-pre")
    post_save.connect(_announce, sender=ClientRequest, dispatch_uid="alerts-post")


# ── matching ──────────────────────────────────────────────────────────────────────────────
def _filters_match(filters: dict, card: dict) -> bool:
    """All given filters must hold. A search with no filters matches nothing (no spam)."""
    from apps.search.text import normalize_text, search_tokens

    skills = {str(s).lower() for s in filters.get("skills") or []}
    query = str(filters.get("query") or "")
    min_budget = filters.get("minBudget") or 0
    if not (skills or query.strip() or min_budget):
        return False
    if skills and not skills & {s.lower() for s in card["skills"]}:
        return False
    if query.strip():
        text = normalize_text(card["title"], card["summary"])
        if not all(t in text for t in search_tokens(query)):
            return False
    if min_budget:
        top = opp._budget_max(card.get("budgetText", ""))
        if top is not None and top < float(min_budget):
            return False
    return True


def clean_filters(raw) -> dict:
    """Only the three known filters, each typed. Anything else is dropped."""
    from rest_framework.exceptions import ValidationError

    raw = raw if isinstance(raw, dict) else {}
    out: dict = {}
    if raw.get("query"):
        out["query"] = str(raw["query"]).strip()[:200]
    skills = raw.get("skills") or []
    if not isinstance(skills, list) or len(skills) > 10:
        raise ValidationError({"filters": "Send at most 10 skills."})
    if skills:
        out["skills"] = [str(s).strip().lower()[:80] for s in skills if str(s).strip()]
    if raw.get("minBudget") not in (None, "", 0):
        try:
            out["minBudget"] = max(0, int(raw["minBudget"]))
        except (TypeError, ValueError):
            raise ValidationError({"filters": "minBudget must be a whole number."}) from None
    if not out:
        raise ValidationError({"filters": "Add a word, a skill or a minimum budget."})
    return out


def _request_card(request_uuid):
    from apps.engagement.models import ClientRequest
    from apps.search import builders

    r = ClientRequest.objects.filter(uuid=request_uuid).first()
    if r is None or r.status not in _OPEN:
        return None, None
    return r, builders.build_request(r)["card"]


@register(
    "alerts.match_new",
    queue="default",
    timeout_s=120,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p.get("event_id") or p["run_key"],
)
def match_new(payload: dict) -> dict:
    request, card = _request_card(payload["aggregate_id"])
    if request is None:
        return {"matched": 0, "instant": 0}
    from . import notify as notify_mod

    matched = instant = 0
    searches = (
        SavedSearch.objects.filter(active=True, kind="request")
        .exclude(user_id=request.owner_user_id)
        .select_related("user")
    )
    facts_by_user: dict = {}
    for s in searches.iterator(chunk_size=200):
        if not _filters_match(s.filters, card):
            continue
        facts = facts_by_user.get(s.user_id) or facts_by_user.setdefault(
            s.user_id, opp._provider_facts(s.user)
        )
        score, _reasons, relevant = opp.score(card, facts)
        if not relevant:
            continue
        hit, created = SavedSearchHit.objects.get_or_create(
            search=s, request_uuid=request.uuid, defaults={"score": score}
        )
        if not created:
            continue
        matched += 1
        # Instant only for a strong match from someone who can take work (not unavailable).
        free = facts[2] in ("available", "limited")
        if s.alert_mode == "instant" and score >= STRONG_SCORE and free:
            notify_mod.notify(
                s.user,
                "opportunity.strong_match",
                str(request.uuid),
                {
                    "category": "opportunities",
                    "title": _text(s.user, "strong_title"),
                    "body": request.title[:200],
                    "requestId": str(request.uuid),
                },
            )
            hit.delivered_at = timezone.now()
            hit.save(update_fields=["delivered_at", "updated_at"])
            instant += 1
    return {"matched": matched, "instant": instant}


_TEXT = {
    "en": {
        "strong_title": "A strong match for your saved search",
        "digest_title": "{n} new requests match your saved searches",
    },
    "ar": {
        "strong_title": "طلب يطابق بحثك المحفوظ بقوة",
        "digest_title": "{n} طلبات جديدة تطابق عمليات البحث المحفوظة",
    },
}


def _text(user, key: str, **fmt) -> str:
    from .notify import _lang

    return _TEXT[_lang(user)][key].format(**fmt)


@register(
    "alerts.send_digest",
    queue="bulk",
    timeout_s=600,
    max_retries=1,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def send_digest(payload: dict) -> dict:
    """One notification per user for every undelivered hit (digest searches, weak matches)."""
    from . import notify as notify_mod

    pending = (
        SavedSearchHit.objects.filter(delivered_at__isnull=True)
        .select_related("search__user")
        .order_by("created_at")
    )
    by_user: dict = {}
    for h in pending:
        by_user.setdefault(h.search.user_id, []).append(h)
    day = timezone.localdate().isoformat()
    for hits in by_user.values():
        user = hits[0].search.user
        ids = {h.request_uuid for h in hits}
        notify_mod.notify(
            user,
            "opportunity.digest",
            day,
            {
                "category": "opportunities",
                "title": _text(user, "digest_title", n=len(ids)),
                "body": "",
                "count": len(ids),
            },
        )
        now = timezone.now()
        for h in hits:
            h.delivered_at = now
            h.save(update_fields=["delivered_at", "updated_at"])
    return {"users": len(by_user)}
