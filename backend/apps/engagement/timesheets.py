"""
Hourly contracts (Spec 08 task 8): time entries, weekly timesheets, client approval,
auto-approval after 5 days, and the billing hook.

Amounts are computed here from the contract's rate. The client never sends one.

shortcut: approval emits `timesheet.billing_requested` and marks the sheet `billing_status =
pending`. Posting the charge to the client's funded balance is Spec 06's ledger work for hourly
funding and is not built; nothing here moves money.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.core import audit
from apps.core.events import emit

from .access import is_client_side, notify_both, visible_contracts
from .contracts import ContractRefused
from .models import ContractRecord, TimeEntry, Timesheet

AUTO_APPROVE_DAYS = 5
MAX_BACKDATE_DAYS = 31


class EntryInput(drf.Serializer):
    date = drf.DateField()
    minutes = drf.IntegerField(min_value=1, max_value=1440)
    description = drf.CharField(max_length=500)


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def contract_for(user, contract_id) -> ContractRecord:
    try:
        c = (
            visible_contracts(user)
            .select_related("owner_user", "provider_user")
            .filter(uuid=contract_id)
            .first()
        )
    except (ValueError, TypeError):
        c = None
    if c is None:
        raise NotFound("Contract not found.")
    return c


def sheet_json(ts: Timesheet, entries=None) -> dict:
    entries = entries if entries is not None else list(ts.entries.all())
    return {
        "id": str(ts.uuid),
        "weekStart": ts.week_start.isoformat(),
        "status": ts.status,
        "totalMinutes": ts.total_minutes,
        "amount": str(ts.amount),
        "billingStatus": ts.billing_status,
        "autoApproveAt": ts.auto_approve_at.isoformat() if ts.auto_approve_at else None,
        "approvedBySystem": ts.approved_by_system,
        "entries": [
            {
                "id": str(e.uuid),
                "date": e.date.isoformat(),
                "minutes": e.minutes,
                "description": e.description,
            }
            for e in entries
        ],
    }


def _amount(contract: ContractRecord, minutes: int) -> Decimal:
    return (Decimal(minutes) * (contract.hourly_rate or Decimal("0")) / Decimal(60)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def _recount(ts: Timesheet) -> None:
    ts.total_minutes = ts.entries.aggregate(t=Sum("minutes"))["t"] or 0
    ts.save(update_fields=["total_minutes", "updated_at"])


def log_time(user, contract_id, data: dict) -> TimeEntry:
    c = contract_for(user, contract_id)
    if c.provider_user_id != user.id:
        raise PermissionDenied("Only the provider logs time.")
    if c.billing_mode != "hourly" or c.status != "active":
        raise ContractRefused("Time can be logged on an active hourly contract only.")
    s = EntryInput(data=data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    today = timezone.localdate()
    if d["date"] > today or (today - d["date"]).days > MAX_BACKDATE_DAYS:
        raise drf.ValidationError({"date": "Use a date from the last 31 days, not in the future."})
    ws = week_start(d["date"])
    with transaction.atomic():
        try:
            with transaction.atomic():
                Timesheet.objects.get_or_create(contract=c, week_start=ws)
        except IntegrityError:
            pass
        ts = Timesheet.objects.select_for_update().get(contract=c, week_start=ws)
        if ts.status != "open":
            raise ContractRefused("This week was already sent in. It cannot take new time.")
        cap = c.weekly_cap_minutes
        if cap and ts.total_minutes + d["minutes"] > cap:
            raise ContractRefused("This entry goes over the weekly cap of the contract.")
        entry = TimeEntry.objects.create(
            contract=c,
            timesheet=ts,
            provider_user=user,
            date=d["date"],
            minutes=d["minutes"],
            description=d["description"].strip(),
        )
        _recount(ts)
    return entry


def delete_entry(user, contract_id, entry_id) -> None:
    c = contract_for(user, contract_id)
    with transaction.atomic():
        e = (
            TimeEntry.objects.select_related("timesheet")
            .filter(uuid=entry_id, contract=c, provider_user=user)
            .first()
        )
        if e is None:
            raise NotFound("Entry not found.")
        ts = Timesheet.objects.select_for_update().get(pk=e.timesheet_id)
        if ts.status != "open":
            raise ContractRefused("This week was already sent in.")
        e.delete()
        _recount(ts)


def submit(user, contract_id, week: date) -> Timesheet:
    c = contract_for(user, contract_id)
    if c.provider_user_id != user.id:
        raise PermissionDenied("Only the provider sends a timesheet.")
    with transaction.atomic():
        ts = (
            Timesheet.objects.select_for_update()
            .filter(contract=c, week_start=week_start(week))
            .first()
        )
        if ts is None or ts.total_minutes == 0:
            raise ContractRefused("There is no time to send for that week.")
        if ts.status != "open":
            raise ContractRefused("This week was already sent in.")
        now = timezone.now()
        ts.status = "submitted"
        ts.submitted_at = now
        ts.auto_approve_at = now + timedelta(days=AUTO_APPROVE_DAYS)
        ts.amount = _amount(c, ts.total_minutes)
        ts.save()
        audit.record(
            "timesheet.submitted", resource_type="timesheet", resource_id=str(ts.uuid),
            after={"minutes": ts.total_minutes}, actor=user,
        )  # fmt: skip
        notify_both(
            c.owner_user, "timesheet.submitted", ts.uuid,
            ("A timesheet needs your review", c.title), ("سجل ساعات بانتظار مراجعتك", c.title),
        )  # fmt: skip
    return ts


def _approve(ts: Timesheet, c: ContractRecord, *, by_system: bool, actor=None) -> None:
    ts.status = "approved"
    ts.approved_at = timezone.now()
    ts.approved_by_system = by_system
    ts.billing_status = "pending"
    ts.save()
    audit.record(
        "timesheet.approved", resource_type="timesheet", resource_id=str(ts.uuid),
        after={"system": by_system, "amount": str(ts.amount)}, actor=actor,
    )  # fmt: skip
    emit(
        "timesheet.billing_requested",
        "timesheet",
        str(ts.uuid),
        {
            "contract": str(c.uuid),
            "amount": str(ts.amount),
            "currency": c.currency,
            "reference": f"timesheet:{ts.uuid}",  # the unique ledger reference for Spec 06
        },
    )
    notify_both(
        c.provider_user, "timesheet.approved", ts.uuid, ("Your timesheet was approved", c.title),
        ("تم اعتماد سجل ساعاتك", c.title),
    )  # fmt: skip


def approve(user, contract_id, week: date) -> Timesheet:
    c = contract_for(user, contract_id)
    if not is_client_side(user, c):
        raise PermissionDenied("Only the client approves a timesheet.")
    with transaction.atomic():
        ts = (
            Timesheet.objects.select_for_update()
            .filter(contract=c, week_start=week_start(week))
            .first()
        )
        if ts is None:
            raise NotFound("Timesheet not found.")
        if ts.status != "submitted":
            raise ContractRefused("Only a sent timesheet can be approved.")
        _approve(ts, c, by_system=False, actor=user)
    return ts


def dispute(user, contract_id, week: date, reason: str) -> Timesheet:
    """The client disputes the week: auto-approval stops until it is settled."""
    if len((reason or "").strip()) < 10:
        raise drf.ValidationError({"reason": "Write at least 10 characters."})
    c = contract_for(user, contract_id)
    if not is_client_side(user, c):
        raise PermissionDenied("Only the client can dispute a timesheet.")
    with transaction.atomic():
        ts = (
            Timesheet.objects.select_for_update()
            .filter(contract=c, week_start=week_start(week))
            .first()
        )
        if ts is None:
            raise NotFound("Timesheet not found.")
        if ts.status != "submitted":
            raise ContractRefused("Only a sent timesheet can be disputed.")
        ts.status = "disputed"
        ts.auto_approve_at = None
        ts.save()
        audit.record(
            "timesheet.disputed", resource_type="timesheet", resource_id=str(ts.uuid),
            reason=reason[:500], actor=user,
        )  # fmt: skip
        notify_both(
            c.provider_user, "timesheet.disputed", ts.uuid, ("A timesheet was disputed", c.title),
            ("تم الاعتراض على سجل ساعات", c.title),
        )  # fmt: skip
    return ts


def auto_approve_due(now=None) -> int:
    """Engine body: approve sheets whose 5 days passed and that nobody disputed."""
    now = now or timezone.now()
    ids = list(
        Timesheet.objects.filter(status="submitted", auto_approve_at__lte=now).values_list(
            "pk", flat=True
        )[:500]
    )
    done = 0
    for pk in ids:
        with transaction.atomic():
            ts = Timesheet.objects.select_for_update().select_related("contract").get(pk=pk)
            if ts.status != "submitted":
                continue
            _approve(ts, ts.contract, by_system=True)
            done += 1
    return done


def sheets(contract: ContractRecord) -> list[dict]:
    return [
        sheet_json(ts, list(ts.entries.all()))
        for ts in contract.timesheets.prefetch_related("entries")[:60]
    ]
