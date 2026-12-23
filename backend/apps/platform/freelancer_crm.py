"""
Leads and clients for the Freelancer OS CRM (Spec 10 task 9, requirement 4.1).

Every row belongs to one user (`owner_user`). All lookups are scoped to the caller, so another
user's id answers "not found". Money fields are stored as typed by the owner of the record; they
are the freelancer's own notes about off-platform work, never platform money.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from rest_framework.exceptions import NotFound, ValidationError

from apps.core import audit

from .models import ClientRecord, Lead

STAGES = ("new", "qualified", "proposal", "negotiation", "won", "lost")
RISKS = ("low", "medium", "high")
PAYMENT_STATUSES = ("current", "pending", "overdue")
MAX_ROWS = 500
MAX_NOTES = 100
_MAX_VALUE = Decimal("999999999999")


def _text(data: dict, key: str, limit: int, *, required=False) -> str | None:
    if key not in data:
        if required:
            raise ValidationError({key: "This field is required."})
        return None
    value = data[key]
    if not isinstance(value, str):
        raise ValidationError({key: "Enter text."})
    value = value.strip()[:limit]
    if required and not value:
        raise ValidationError({key: "This field is required."})
    return value


def _money(data: dict, key: str):
    if key not in data:
        return None
    try:
        value = Decimal(str(data[key]))
    except (InvalidOperation, ValueError):
        raise ValidationError({key: "Enter a number."}) from None
    if not value.is_finite() or value < 0 or value > _MAX_VALUE:
        raise ValidationError({key: "The amount is out of range."})
    return value.quantize(Decimal("0.01"))


_CLEAR = object()  # a date sent as null or "": empty the field


def _day(data: dict, key: str):
    if key not in data:
        return None
    if data[key] in (None, ""):
        return _CLEAR
    try:
        return date.fromisoformat(str(data[key]))
    except ValueError:
        raise ValidationError({key: "Use a date like 2026-03-31."}) from None


def _choice(data: dict, key: str, allowed: tuple):
    if key not in data:
        return None
    if data[key] not in allowed:
        raise ValidationError({key: f"Use one of: {', '.join(allowed)}."})
    return data[key]


def _apply(obj, values: dict) -> None:
    for attr, value in values.items():
        if value is _CLEAR:
            setattr(obj, attr, None)
        elif value is not None:
            setattr(obj, attr, value)


def _notes(obj, data: dict) -> None:
    """A new note is appended; notes are never edited in place."""
    note = _text(data, "note", 1000)
    if note:
        if len(obj.notes or []) >= MAX_NOTES:
            raise ValidationError({"note": "This record has too many notes."})
        obj.notes = [*(obj.notes or []), note]


# ── leads ─────────────────────────────────────────────────────────────────────────────────
def _lead_values(data: dict) -> dict:
    return {
        "name": _text(data, "name", 200),
        "company": _text(data, "company", 200),
        "source": _text(data, "source", 120),
        "stage": _choice(data, "stage", STAGES),
        "value": _money(data, "value"),
        "next_step": _text(data, "nextStep", 255),
        "next_step_at": _day(data, "nextStepAt"),
    }


def create_lead(user, data: dict) -> Lead:
    if Lead.objects.filter(owner_user=user).count() >= MAX_ROWS:
        raise ValidationError({"detail": "You have reached the limit of leads."})
    values = _lead_values({**data, "name": _text(data, "name", 200, required=True)})
    lead = Lead(owner_user=user)
    _apply(lead, values)
    _notes(lead, data)
    lead.save()
    audit.record("crm.lead.created", resource_type="lead", resource_id=str(lead.uuid))
    return lead


def get_lead(user, lead_id) -> Lead:
    lead = Lead.objects.filter(owner_user=user, uuid=lead_id).first()
    if lead is None:
        raise NotFound("Lead not found.")
    return lead


def update_lead(user, lead_id, data: dict) -> Lead:
    lead = get_lead(user, lead_id)
    if "name" in data:
        _text(data, "name", 200, required=True)
    _apply(lead, _lead_values(data))
    _notes(lead, data)
    lead.save()
    audit.record("crm.lead.updated", resource_type="lead", resource_id=str(lead.uuid))
    return lead


def delete_lead(user, lead_id) -> None:
    lead = get_lead(user, lead_id)
    audit.record("crm.lead.deleted", resource_type="lead", resource_id=str(lead.uuid))
    lead.delete()


# ── clients ───────────────────────────────────────────────────────────────────────────────
def _client_values(data: dict) -> dict:
    satisfaction = None
    if "satisfaction" in data:
        try:
            satisfaction = float(data["satisfaction"])
        except (TypeError, ValueError):
            raise ValidationError({"satisfaction": "Enter a number from 0 to 5."}) from None
        if not 0 <= satisfaction <= 5:
            raise ValidationError({"satisfaction": "Enter a number from 0 to 5."})
    return {
        "name": _text(data, "name", 200),
        "company": _text(data, "company", 200),
        "last_engagement": _text(data, "lastEngagement", 120),
        "since": _day(data, "since"),
        "lifetime_value": _money(data, "lifetimeValue"),
        "risk": _choice(data, "risk", RISKS),
        "payment_status": _choice(data, "paymentStatus", PAYMENT_STATUSES),
        "satisfaction": satisfaction,
    }


def create_client(user, data: dict) -> ClientRecord:
    if ClientRecord.objects.filter(owner_user=user).count() >= MAX_ROWS:
        raise ValidationError({"detail": "You have reached the limit of clients."})
    values = _client_values({**data, "name": _text(data, "name", 200, required=True)})
    row = ClientRecord(owner_user=user)
    _apply(row, values)
    _notes(row, data)
    row.save()
    audit.record("crm.client.created", resource_type="client", resource_id=str(row.uuid))
    return row


def get_client(user, client_id) -> ClientRecord:
    row = ClientRecord.objects.filter(owner_user=user, uuid=client_id).first()
    if row is None:
        raise NotFound("Client not found.")
    return row


def update_client(user, client_id, data: dict) -> ClientRecord:
    row = get_client(user, client_id)
    if "name" in data:
        _text(data, "name", 200, required=True)
    _apply(row, _client_values(data))
    _notes(row, data)
    row.save()
    audit.record("crm.client.updated", resource_type="client", resource_id=str(row.uuid))
    return row


def delete_client(user, client_id) -> None:
    row = get_client(user, client_id)
    audit.record("crm.client.deleted", resource_type="client", resource_id=str(row.uuid))
    row.delete()
