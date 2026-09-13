"""
Dynamic quote engine + pricing intelligence (blueprint §18, spec 09).

Deterministic, explainable line-item pricing: base + add-ons + complexity + timeline (rush)
+ team scaling → subtotal, then platform fee + taxes → total. All money is Decimal, rounded
to cents. Returns the frontend `DynamicQuote` shape.
"""

from __future__ import annotations

import uuid as uuidlib
from decimal import ROUND_HALF_UP, Decimal

from .models import FeeSchedule

CENTS = Decimal("0.01")


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENTS, rounding=ROUND_HALF_UP)


def _line(label, detail, amount, kind):
    return {
        "id": uuidlib.uuid4().hex,
        "label": label,
        "detail": detail,
        "amount": float(_money(amount)),
        "kind": kind,
    }


def build_quote(payload: dict, fee_schedule: FeeSchedule | None = None) -> dict:
    fs = fee_schedule or FeeSchedule.active()
    currency = payload.get("currency", "USD")
    base = _money(payload.get("base", 0))
    complexity = Decimal(str(payload.get("complexity", 1) or 1))
    rush = bool(payload.get("rush"))
    team_size = int(payload.get("teamSize", 1) or 1)
    weeks = int(payload.get("weeks", 0) or 0)
    taxable = bool(payload.get("taxable"))
    addons = payload.get("addons") or []

    lines = [_line("Base engagement", "Core scope of work", base, "base")]

    addon_total = Decimal("0")
    for a in addons:
        amt = _money(a.get("amount", 0))
        addon_total += amt
        lines.append(_line(a.get("label", "Add-on"), a.get("detail", ""), amt, "addon"))

    running = base + addon_total

    # Complexity multiplier applied to (base + addons).
    if complexity and complexity != Decimal("1"):
        comp_amount = _money(running * (complexity - Decimal("1")))
        if comp_amount != 0:
            lines.append(
                _line("Complexity", f"×{complexity} complexity factor", comp_amount, "complexity")
            )
            running += comp_amount

    # Team scaling: each member beyond the first adds 85% of a base share.
    if team_size > 1:
        per_member = _money(base * Decimal("0.85"))
        team_amount = _money(per_member * (team_size - 1))
        lines.append(_line("Team scaling", f"{team_size} specialists", team_amount, "team"))
        running += team_amount

    # Rush surcharge on the running subtotal.
    if rush:
        rush_amount = _money(running * (fs.rush_surcharge_pct / Decimal("100")))
        lines.append(
            _line("Rush delivery", f"+{fs.rush_surcharge_pct}% expedited", rush_amount, "timeline")
        )
        running += rush_amount

    subtotal = _money(running)

    platform_fee = _money(subtotal * (fs.platform_fee_pct / Decimal("100")))
    lines.append(_line("Platform fee", f"{fs.platform_fee_pct}% service fee", platform_fee, "fee"))

    taxes = (
        _money((subtotal + platform_fee) * (fs.tax_pct / Decimal("100"))) if taxable else _money(0)
    )
    if taxes != 0:
        lines.append(_line("Taxes", f"{fs.tax_pct}% tax", taxes, "tax"))

    total = _money(subtotal + platform_fee + taxes)

    return {
        "id": uuidlib.uuid4().hex,
        "currency": currency,
        "lines": lines,
        "subtotal": float(subtotal),
        "platformFee": float(platform_fee),
        "taxes": float(taxes),
        "total": float(total),
        "weeks": weeks,
        "teamSize": team_size,
        "note": _note(rush, team_size, taxable),
    }


def _note(rush, team_size, taxable):
    bits = []
    if rush:
        bits.append("expedited delivery")
    if team_size > 1:
        bits.append(f"{team_size}-person team")
    if taxable:
        bits.append("tax included")
    return (
        ("Quote reflects " + ", ".join(bits) + ".")
        if bits
        else "Transparent line-item pricing. Funds held in escrow until milestones are accepted."
    )


# ── pricing intelligence (freelancer OS) ─────────────────────────────────────
def pricing_intelligence(payload: dict) -> dict:
    base = float(payload.get("base", 0) or 0)
    complexity = float(payload.get("complexity", 1) or 1)
    urgency = float(payload.get("urgency", 1) or 1)
    demand = float(payload.get("demand", 1) or 1)

    recommended = round(max(base, 50) * complexity * (0.9 + 0.1 * urgency) * (0.9 + 0.1 * demand))
    lo = round(recommended * 0.82 / 50) * 50
    hi = round(recommended * 1.24 / 50) * 50

    return {
        "suggestedRange": {"min": lo, "max": hi, "currency": "USD"},
        "recommended": recommended,
        "marketPercentile": min(95, 55 + int(demand * 6)),
        "historicalWinRatePct": 62,
        "demandIndex": round(demand, 2),
        "complexityIndex": round(complexity, 2),
        "urgencyIndex": round(urgency, 2),
        "availabilityIndex": 0.7,
        "drivers": [
            {"label": "Complexity", "effect": f"×{complexity:g}"},
            {"label": "Urgency", "effect": f"×{0.9 + 0.1 * urgency:.2f}"},
            {"label": "Market demand", "effect": f"×{0.9 + 0.1 * demand:.2f}"},
        ],
        "reasoning": (
            "Recommended rate balances your base, scope complexity, urgency and "
            "current market demand for this skill."
        ),
    }
