"""
Cost control: pricing, cost estimate and budget reserve -> commit.

Budgets (USD): per user per day, per organization per month, per engine per day, global per month.
Limits come from `settings.AI_BUDGETS_USD`. A call first RESERVES its estimated cost on every
scope; if any scope would go over its limit the call is refused (the caller returns the
deterministic answer with `ai_status = "budget_exceeded"`). After the call the reservation is
replaced by the real cost (`commit`), or dropped (`release`).

Counters live in `AIBudgetUsage` rows updated under a row lock, so they are correct on SQLite
and PostgreSQL and survive a Redis outage.
shortcut: DB counters, one row lock per scope per call. Move to Redis INCRBYFLOAT if AI calls
exceed a few per second.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import AIBudgetUsage, AIPricing

_M = Decimal(1_000_000)
DEFAULT_LIMITS = {
    "user_daily": 0.5,
    "org_monthly": 25.0,
    "engine_daily": 10.0,
    "global_monthly": 300.0,
}


class NoPricing(Exception):
    """The model has no AIPricing row: the call is refused instead of running unmetered."""


def price_row(model: str) -> AIPricing:
    row = AIPricing.objects.filter(model=model).first()
    if row is None:
        raise NoPricing(model)
    return row


def cost_usd(model: str, tokens_in: int, tokens_out: int, tokens_cached: int = 0, batch=False):
    p = price_row(model)
    fresh = max(tokens_in - tokens_cached, 0)
    total = (
        Decimal(fresh) * p.input_per_mtok
        + Decimal(tokens_cached) * p.cached_input_per_mtok
        + Decimal(tokens_out) * p.output_per_mtok
    ) / _M
    if batch:
        total *= p.batch_discount
    return total.quantize(Decimal("0.000001"))


def estimate_tokens(text: str) -> int:
    # Arabic and English both average under 3 characters per token on the safe side.
    return max(len(text) // 3, 1)


def limits() -> dict:
    return {**DEFAULT_LIMITS, **getattr(settings, "AI_BUDGETS_USD", {})}


def scopes(actor, org_ref: str, engine: str, now=None) -> list[tuple[str, str, Decimal]]:
    now = now or timezone.now()
    day, month = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")
    lim = limits()
    out = [
        (f"engine:{engine}", day, Decimal(str(lim["engine_daily"]))),
        ("global", month, Decimal(str(lim["global_monthly"]))),
    ]
    if actor is not None and getattr(actor, "pk", None):
        out.append((f"user:{actor.pk}", day, Decimal(str(lim["user_daily"]))))
    if org_ref:
        out.append((f"org:{org_ref}", month, Decimal(str(lim["org_monthly"]))))
    return sorted(out)  # fixed lock order


@dataclass
class Reservation:
    scopes: list[tuple[str, str, Decimal]]
    amount: Decimal


def reserve(scope_list, amount: Decimal) -> Reservation | None:
    """Reserve `amount` on every scope, or on none. None means a limit would be exceeded."""
    with transaction.atomic():
        rows = []
        for scope, period, limit in scope_list:
            AIBudgetUsage.objects.get_or_create(scope=scope, period=period)
            row = AIBudgetUsage.objects.select_for_update().get(scope=scope, period=period)
            if row.spent_usd + row.reserved_usd + amount > limit:
                return None
            rows.append(row)
        for row in rows:
            row.reserved_usd += amount
            row.save(update_fields=["reserved_usd", "updated_at"])
    return Reservation(list(scope_list), amount)


def _settle(res: Reservation, actual: Decimal) -> None:
    with transaction.atomic():
        for scope, period, _limit in res.scopes:
            row = AIBudgetUsage.objects.select_for_update().get(scope=scope, period=period)
            row.reserved_usd = max(row.reserved_usd - res.amount, Decimal(0))
            row.spent_usd += actual
            row.save(update_fields=["reserved_usd", "spent_usd", "updated_at"])


def commit(res: Reservation, actual: Decimal) -> None:
    _settle(res, Decimal(actual))


def release(res: Reservation) -> None:
    _settle(res, Decimal(0))
