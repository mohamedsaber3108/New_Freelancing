"""Engines of the contracts and workspace spec (Spec 08). Imports are lazy, as in finance."""

from __future__ import annotations

from apps.engine.registry import register

_RUN_KEY = lambda p: p["run_key"]  # noqa: E731


@register(
    "engagement.expire_proposals",
    queue="default",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def expire_proposals(payload: dict) -> dict:
    from . import decisions

    return {"expired": decisions.expire_due()}


@register(
    "engagement.auto_approve_timesheets",
    queue="default",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def auto_approve_timesheets(payload: dict) -> dict:
    from . import timesheets

    approved = timesheets.auto_approve_due()
    return {"approved": approved, "billed": timesheets.bill_pending()}


@register(
    "engagement.bill_timesheet",
    queue="critical",
    timeout_s=120,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def bill_timesheet(payload: dict) -> dict:
    """An approved hourly timesheet: charge it to the client's funded balance (Spec 08 req 6.3)."""
    from . import timesheets
    from .models import Timesheet

    ts = Timesheet.objects.filter(uuid=payload["payload"]["timesheet_id"]).first()
    if ts is None:
        return {"skipped": "no timesheet"}
    return {"billing": timesheets.bill(ts.pk)}


@register(
    "engagement.risk_scan",
    queue="default",
    timeout_s=600,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def risk_scan(payload: dict) -> dict:
    from . import monitoring

    return monitoring.scan_all()


@register(
    "engagement.progress_digest",
    queue="bulk",
    timeout_s=900,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def progress_digest(payload: dict) -> dict:
    from . import monitoring

    return monitoring.send_digests()
