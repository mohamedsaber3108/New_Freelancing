"""
Server-side product analytics (Spec 15, requirement 4).

* An event is stored only if the user has granted the `cookie_analytics` consent purpose (the
  consent records of apps.legal). No record, a denied record or a withdrawn record means: drop it.
* The user is stored as a keyed hash. Properties are limited to short scalars and may not carry
  fields that look like contact data.
* The forwarder to PostHog is a hook that is off unless ANALYTICS_FORWARD_ENABLED is set. It uses
  one plain HTTPS call, no package, and only ever sees events that passed the consent check.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Min
from django.db.models.functions import TruncWeek
from django.utils import timezone

from .models import AnalyticsEvent

logger = logging.getLogger("usam")

# Ordered funnel. Names are what staff see; `SOURCE_EVENTS` says which outbox event feeds each.
# "Contract signed" comes from the `contract.signed` outbox event, tied to the user who signed
# (the Signature row for that contract and role).
FUNNEL_STEPS = (
    "intake_started",
    "brief_ready",
    "route_chosen",
    "proposal_sent",
    "contract_signed",
    "funded",
    "accepted",
)
SOURCE_EVENTS = {
    "discovery.requested": "intake_started",
    "proposal.sent": "proposal_sent",
    "contract.signed": "contract_signed",
    "order.funded": "funded",
    "milestone.accepted": "accepted",
}
# The browser may report only steps the server cannot see on its own.
CLIENT_EVENT_NAMES = frozenset({"brief_ready", "route_chosen"})

MAX_PROPS = 12
MAX_VALUE_LEN = 120
_PII_KEYS = ("email", "phone", "name", "password", "token", "address", "ip", "card", "iban")


class InvalidEvent(ValueError):
    pass


def _key() -> bytes:
    return ("analytics:" + settings.SECRET_KEY).encode()


def hash_value(value: str) -> str:
    return hmac.new(_key(), str(value).encode(), hashlib.sha256).hexdigest()


def user_hash(user) -> str:
    return hash_value(str(user.uuid))


def has_analytics_consent(user) -> bool:
    from apps.legal.models import ConsentPurpose, ConsentRecord, ConsentStatus

    if user is None or not getattr(user, "is_authenticated", True):
        return False
    return ConsentRecord.objects.filter(
        user=user, purpose=ConsentPurpose.COOKIE_ANALYTICS, status=ConsentStatus.GRANTED
    ).exists()


def clean_props(props) -> dict:
    """Return a safe copy of `props` or raise InvalidEvent."""
    if props in (None, ""):
        return {}
    if not isinstance(props, dict):
        raise InvalidEvent("props must be an object")
    if len(props) > MAX_PROPS:
        raise InvalidEvent("too many props")
    out = {}
    for key, value in props.items():
        k = str(key)
        if not k.isidentifier() or len(k) > 40:
            raise InvalidEvent("bad prop name")
        if any(bad in k.lower() for bad in _PII_KEYS):
            raise InvalidEvent("props may not carry personal data")
        if isinstance(value, bool) or value is None or isinstance(value, (int, float)):
            out[k] = value
        elif isinstance(value, str) and len(value) <= MAX_VALUE_LEN:
            out[k] = value
        else:
            raise InvalidEvent("prop values must be short scalars")
    return out


def record_event(
    user, name: str, props=None, *, source: str = "server", ts=None, organization_id: str = ""
) -> AnalyticsEvent | None:
    """Store one event if the user consented. Returns None when it was dropped."""
    if name not in FUNNEL_STEPS:
        raise InvalidEvent("unknown event name")
    props = clean_props(props)
    if not has_analytics_consent(user):
        return None
    event = AnalyticsEvent.objects.create(
        name=name,
        user_hash=user_hash(user),
        organization_id=organization_id[:64],
        props=props,
        source=source,
        ts=ts or timezone.now(),
    )
    if settings.ANALYTICS_FORWARD_ENABLED:
        transaction.on_commit(lambda: forward(event))
    return event


# ── Forwarder hook (off by default) ──────────────────────────────────────────
def forward(event: AnalyticsEvent) -> bool:
    """Send one stored event to PostHog. Never raises; returns True when it was sent."""
    host, key = settings.POSTHOG_HOST.rstrip("/"), settings.POSTHOG_PROJECT_KEY
    if not (settings.ANALYTICS_FORWARD_ENABLED and host.startswith("https://") and key):
        return False
    body = json.dumps(
        {
            "api_key": key,
            "event": event.name,
            "distinct_id": event.user_hash,
            "properties": {**event.props, "source": event.source},
            "timestamp": event.ts.isoformat(),
        }
    ).encode()
    req = urllib.request.Request(  # noqa: S310 - https scheme checked above
        f"{host}/capture/", data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=2):  # noqa: S310  # nosec B310
            return True
    except Exception:  # noqa: BLE001 - analytics must never break a request
        logger.warning("analytics forward failed for event %s", event.pk)
        return False


# ── Staff funnel and retention ───────────────────────────────────────────────
def funnel_by_week(weeks: int = 8) -> dict:
    """Distinct users per funnel step per week, and step-to-step conversion.

    Conversion of a step = users at the step / users at the previous step in the same week.
    shortcut: computed from the events table on demand, bounded to `weeks` (max 26). Add the
    daily rollup table before this scans more than a few million rows.
    """
    weeks = max(1, min(int(weeks), 26))
    since = timezone.now() - timedelta(weeks=weeks)
    rows = (
        AnalyticsEvent.objects.filter(ts__gte=since, name__in=FUNNEL_STEPS)
        .annotate(week=TruncWeek("ts"))
        .values("week", "name")
        .annotate(users=Count("user_hash", distinct=True))
        .order_by("week")
    )
    by_week: dict = {}
    for r in rows:
        by_week.setdefault(r["week"].date().isoformat(), {})[r["name"]] = r["users"]
    out = []
    for week in sorted(by_week):
        counts = by_week[week]
        steps, prev = [], None
        for step in FUNNEL_STEPS:
            n = counts.get(step, 0)
            steps.append(
                {
                    "step": step,
                    "users": n,
                    "conversion": round(n / prev, 4) if prev else None,
                }
            )
            prev = n
        out.append({"week": week, "steps": steps})
    return {"steps": list(FUNNEL_STEPS), "weeks": out}


def retention_cohorts(weeks: int = 8) -> list[dict]:
    """Weekly cohorts by first event; `retained[i]` = users with any event i weeks later."""
    weeks = max(1, min(int(weeks), 26))
    since = timezone.now() - timedelta(weeks=weeks)
    first = {
        r["user_hash"]: r["first"]
        for r in AnalyticsEvent.objects.values("user_hash").annotate(first=Min("ts"))
        if r["first"] >= since
    }
    if not first:
        return []
    active = (
        AnalyticsEvent.objects.filter(user_hash__in=list(first), ts__gte=since)
        .annotate(week=TruncWeek("ts"))
        .values_list("user_hash", "week")
        .distinct()
    )
    activity: dict[str, set] = {}
    for h, wk in active:
        activity.setdefault(h, set()).add(wk.date())
    cohorts: dict = {}
    for h, ts in first.items():
        start = (ts - timedelta(days=ts.weekday())).date()
        cohorts.setdefault(start, []).append(h)
    out = []
    for start in sorted(cohorts):
        members = cohorts[start]
        retained = []
        for i in range(0, weeks):
            wk = start + timedelta(weeks=i)
            if wk > timezone.now().date():
                break
            retained.append(sum(1 for h in members if wk in activity.get(h, ())))
        out.append({"week": start.isoformat(), "size": len(members), "retained": retained})
    return out
