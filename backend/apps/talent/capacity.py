"""
Capacity / availability-state derivation (blueprint §32).

Derives AVAILABLE / TENTATIVE / COMMITTED / FULLY_BOOKED from committed hours vs the
provider's weekly capacity, and prevents silent overbooking when a new commitment is added.
"""

from __future__ import annotations

AVAILABLE = "available"
TENTATIVE = "tentative"
COMMITTED = "committed"
FULLY_BOOKED = "fully_booked"
UNAVAILABLE = "unavailable"  # same value as talent.Availability.UNAVAILABLE


def committed_hours(provider) -> int:
    return sum(c.hours_per_week for c in provider.commitments.all())


def weekly_capacity(provider) -> int:
    plan = getattr(provider, "availability_plan", None)
    return plan.hours_per_week if plan else 40


def utilisation_pct(provider) -> int:
    cap = weekly_capacity(provider) or 1
    return min(100, round(committed_hours(provider) / cap * 100))


def capacity_state(provider) -> str:
    cap = weekly_capacity(provider)
    used = committed_hours(provider)
    if cap <= 0 or used >= cap:
        return FULLY_BOOKED
    if used == 0:
        return AVAILABLE
    if used >= cap * 0.8:
        return COMMITTED
    return TENTATIVE


def _day(value):
    from datetime import date

    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def on_vacation(provider, today=None) -> bool:
    """True when today falls inside one of the provider's vacation ranges ({from, to, label})."""
    from datetime import date

    plan = getattr(provider, "availability_plan", None)
    today = today or date.today()
    for v in (plan.vacations if plan else None) or []:
        start, end = _day(v.get("from")), _day(v.get("to"))
        if start and end and start <= today <= end:
            return True
    return False


def effective_availability(provider) -> str:
    """The availability matching uses: 'unavailable' while on vacation, else the stored value."""
    return UNAVAILABLE if on_vacation(provider) else provider.availability


def can_commit(provider, additional_hours: int) -> bool:
    """True if the provider has room for additional_hours/week without overbooking."""
    return committed_hours(provider) + additional_hours <= weekly_capacity(provider)


def remaining_hours(provider) -> int:
    return max(0, weekly_capacity(provider) - committed_hours(provider))
