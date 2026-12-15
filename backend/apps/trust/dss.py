"""
Delivery Success Score (Spec 09 task 2). The formula is public: the help page
`/help/delivery-success-score` reads FORMULA_TEXT, WEIGHTS and K from this module through
GET /api/v1/trust/help/dss, so the page and the code cannot disagree.

    raw = 0.30 * first_pass_acceptance + 0.20 * on_time + 0.20 * (1 - weighted_dispute_rate)
          + 0.15 * rehire_rate + 0.15 * review_criteria
    DSS = 100 * (n * raw + k * platform_mean) / (n + k)        n = completed contracts, k = 5

* n counts contracts completed in the last 24 months. k = 5 pulls a provider with few contracts
  toward the platform mean (Bayesian smoothing).
* A component with no data yet (for example no review) is replaced by the platform mean, so
  missing data neither helps nor hurts.
* weighted dispute rate: each dispute on those contracts counts 1 if the client got a full refund,
  0.5 for a split, 0.25 while open, 0 if the provider was paid in full; divided by n, at most 1.
* Private feedback is read by staff and is not part of v1.
* The score is shown only from MIN_CONTRACTS completed contracts; before that: "New talent".

shortcut: a contract's completion time is `Project.updated_at` and a milestone's delivery time is
`submitted_at`. Upgrade when Project gets a `completed_at`.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.db.models import Avg
from django.utils import timezone

from apps.core.models import AuditLog

from .models import ReputationSnapshot

FORMULA_VERSION = "dss-v1"
WEIGHTS = {
    "first_pass_acceptance": Decimal("0.30"),
    "on_time": Decimal("0.20"),
    "dispute_free": Decimal("0.20"),
    "rehire_rate": Decimal("0.15"),
    "review_criteria": Decimal("0.15"),
}
K = 5
MIN_CONTRACTS = 3
WINDOW = timedelta(days=730)
DEFAULT_PLATFORM_MEAN = Decimal("70")  # used until enough providers have a shown score
FORMULA_TEXT = (
    "DSS = 100 x (n x raw + k x platform_mean) / (n + k), with k = 5 and "
    "raw = 0.30 x first-pass acceptance + 0.20 x on-time delivery "
    "+ 0.20 x (1 - weighted dispute rate) "
    "+ 0.15 x rehire rate + 0.15 x review criteria."
)


def platform_mean(now=None) -> Decimal:
    now = now or timezone.now()
    avg = ReputationSnapshot.objects.filter(
        sample_size__gte=MIN_CONTRACTS, formula_version=FORMULA_VERSION,
        created_at__gte=now - timedelta(days=30),
    ).aggregate(a=Avg("score"))["a"]  # fmt: skip
    return Decimal(str(avg)) if avg is not None else DEFAULT_PLATFORM_MEAN


def _contracts(provider, now):
    from apps.engagement.models import Project

    return Project.objects.filter(
        provider=provider, state="accepted", updated_at__gte=now - WINDOW
    ).only("id", "uuid", "client_user_id")


def components(provider, now=None) -> tuple[int, dict]:
    """Return (n, {component: 0..1 or None}) for a provider."""
    from apps.engagement.models import Dispute, Milestone

    from .reviews import avg_criteria

    now = now or timezone.now()
    projects = list(_contracts(provider, now))
    n = len(projects)
    if n == 0:
        return 0, {k: None for k in WEIGHTS}
    ms = list(
        Milestone.objects.filter(project__in=projects, acceptance="accepted").only(
            "uuid", "due", "submitted_at"
        )
    )
    first_pass = None
    if ms:
        revised = (
            AuditLog.objects.filter(
                action="milestone.request_revision", resource_id__in=[str(m.uuid) for m in ms]
            )
            .values("resource_id")
            .distinct()
            .count()
        )
        first_pass = 1 - revised / len(ms)
    dated = [m for m in ms if m.due and m.submitted_at]
    on_time = (
        sum(1 for m in dated if m.submitted_at.date() <= m.due) / len(dated) if dated else None
    )

    weight = Decimal("0")
    for d in Dispute.objects.filter(project__in=projects).select_related("milestone"):
        weight += _dispute_weight(d)
    dispute_free = 1 - min(1.0, float(weight) / n)

    clients = [p.client_user_id for p in projects if p.client_user_id]
    rehire = None
    if clients:
        counts: dict = {}
        for c in clients:
            counts[c] = counts.get(c, 0) + 1
        rehire = sum(1 for v in counts.values() if v >= 2) / len(counts)

    from .reviews import public_reviews

    crit = avg_criteria(public_reviews(provider).exclude(side=""))
    return n, {
        "first_pass_acceptance": first_pass,
        "on_time": on_time,
        "dispute_free": dispute_free,
        "rehire_rate": rehire,
        "review_criteria": float(crit) if crit is not None else None,
    }


def _dispute_weight(d) -> Decimal:
    decision = d.decisions.filter(status="executed").first()
    if decision is None:
        return Decimal("0") if d.status == "resolved" else Decimal("0.25")
    amount = d.milestone.amount if d.milestone_id else None
    if not amount:
        return Decimal("0.5") if decision.refund_amount > 0 else Decimal("0")
    if decision.refund_amount >= amount:
        return Decimal("1")
    return Decimal("0.5") if decision.refund_amount > 0 else Decimal("0")


def score(n: int, comps: dict, mean: Decimal) -> tuple[Decimal, Decimal]:
    """Return (dss 0..100, raw 0..1). Pure: no database."""
    neutral = mean / 100
    raw = sum(
        WEIGHTS[k] * (Decimal(str(comps[k])) if comps.get(k) is not None else neutral)
        for k in WEIGHTS
    )
    dss = 100 * (n * raw + K * neutral) / (n + K)
    return dss.quantize(Decimal("0.1")), raw.quantize(Decimal("0.0001"))


def visible(snapshot) -> bool:
    return bool(snapshot and snapshot.sample_size >= MIN_CONTRACTS)


def view(snapshot) -> dict:
    """What an API returns about a provider's DSS. No number below the minimum sample."""
    if not visible(snapshot):
        return {
            "visible": False,
            "score": None,
            "label": "New talent",
            "sampleSize": snapshot.sample_size if snapshot else 0,
            "minSample": MIN_CONTRACTS,
            "formulaVersion": FORMULA_VERSION,
        }
    return {
        "visible": True,
        "score": snapshot.score,
        "label": None,
        "sampleSize": snapshot.sample_size,
        "minSample": MIN_CONTRACTS,
        "formulaVersion": snapshot.formula_version,
    }


def formula_doc() -> dict:
    """Printed on the help page; one source for the code and the words."""
    return {
        "version": FORMULA_VERSION,
        "formula": FORMULA_TEXT,
        "weights": {k: str(v) for k, v in WEIGHTS.items()},
        "k": K,
        "minContracts": MIN_CONTRACTS,
        "windowMonths": 24,
        "defaultPlatformMean": str(DEFAULT_PLATFORM_MEAN),
    }
