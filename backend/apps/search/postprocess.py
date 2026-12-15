"""
Ranking post-processors for talent search (Spec 10 tasks 10 and 11). Both run after the normal
sort, on results that already passed every filter, and both are off by default.

Pro boost (`FREELANCER_PRO_ENABLED`)
    A provider whose owner has the `profile_boost` entitlement gets BOOST_POINTS added to the
    sort score, only when the real match score is at least BOOST_MIN_SCORE. The boost reorders
    results that already passed the hard filters; it never adds a provider that was filtered
    out and never shows one below the minimum fit. Every boosted card carries
    `promoted: true` and the page shows a "Promoted" label (English and Arabic).

Exploration share (`RANKING_EXPLORATION_SHARE`, 0 = off, at most 0.5)
    The top 3 are never touched. Of the slots after them, the share is reserved at evenly spaced
    fixed positions for the best-scoring providers who have no completed projects yet and whose
    match score is at least EXPLORATION_MIN_SCORE. A candidate is only ever moved up. Cards
    placed this way carry `exploration: true`; impressions and clicks on them are logged under
    mode "talent:explore" so `metrics.exploration_report` can compare them with the rest.
"""

from __future__ import annotations

from django.conf import settings

BOOST_POINTS = 10
BOOST_MIN_SCORE = 50
EXPLORATION_MIN_SCORE = 50
PROTECTED_TOP = 3
MAX_SHARE = 0.5


def _score(card) -> float:
    return card.get("matchScore") or 0


def boost(items: list[dict]) -> list[dict]:
    from apps.platform import freelancer_entitlements as ent

    if not ent.pro_enabled() or not items:
        return items
    from apps.billing.models import Subscription

    ids = [c["id"] for c in items]
    boosted = set(
        Subscription.objects.filter(
            plan=ent.PRO_PLAN, status__in=ent._LIVE_STATUSES, user__providers__uuid__in=ids
        ).values_list("user__providers__uuid", flat=True)
    )
    boosted = {str(u) for u in boosted}
    if not boosted:
        return items
    for c in items:
        if c["id"] in boosted and _score(c) >= BOOST_MIN_SCORE:
            c["promoted"] = True
    # Stable sort: equal effective scores keep the organic order.
    return sorted(items, key=lambda c: -(_score(c) + (BOOST_POINTS if c.get("promoted") else 0)))


def share() -> float:
    try:
        value = float(getattr(settings, "RANKING_EXPLORATION_SHARE", 0) or 0)
    except (TypeError, ValueError):
        return 0.0
    return min(max(value, 0.0), MAX_SHARE)


def _is_new(card) -> bool:
    return (card.get("talent") or {}).get("completedProjects", 1) == 0


def explore(items: list[dict]) -> list[dict]:
    frac = share()
    rest = len(items) - PROTECTED_TOP
    if frac <= 0 or rest <= 0:
        return items
    slots_n = int(frac * rest)
    if slots_n < 1:
        return items
    step = rest // slots_n
    slots = [PROTECTED_TOP + (i + 1) * step - 1 for i in range(slots_n)]
    candidates = [
        (idx, c)
        for idx, c in enumerate(items)
        if idx >= PROTECTED_TOP and _is_new(c) and _score(c) >= EXPLORATION_MIN_SCORE
    ]
    chosen = []  # (slot, card)
    for slot in slots:
        pick = next(((i, c) for i, c in candidates if i > slot), None)
        if pick is None:
            break
        candidates.remove(pick)
        chosen.append((slot, pick[1]))
    if not chosen:
        return items
    moved = {id(c) for _s, c in chosen}
    out = [c for c in items if id(c) not in moved]
    for slot, card in chosen:
        card["exploration"] = True
        out.insert(slot, card)
    return out


def apply(items: list[dict]) -> list[dict]:
    """Boost, then exploration. Returns the list in its final order."""
    return explore(boost(items))
