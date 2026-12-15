"""
Weekly payout batch with maker/checker (spec 06 task 7). No bank API: the batch ends in a CSV
file that finance uploads to the bank by hand.

draft (maker: the weekly job or a staff user) -> approved (checker: a DIFFERENT staff user)
  -> exported (bank file produced; money is now in transit in the ledger) -> paid (staff confirm).

Who is left out of a batch, and why, is returned so staff can see it:
  below the minimum, payout destination changed recently (payouts_allowed), reconciliation
  mismatch open, no active verified destination, verification level too low.

shortcut: velocity limits are not built. The payout safety module has no velocity rule to reuse
and the owner has not set limits.
"""

from __future__ import annotations

import csv
import io
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import audit
from apps.core.events import emit
from apps.finance import ledger, reconciliation
from apps.finance.models import FeeSchedule, PayoutDestination
from apps.finance.payout_safety import payouts_allowed

from .models import PayoutBatch, PayoutBatchItem

ZERO = Decimal("0.00")


class BatchError(ValueError):
    pass


def _required_levels() -> tuple:
    return tuple(
        getattr(
            settings, "PAYOUT_REQUIRED_VERIFICATION", ("identity", "business", "enterprise")
        )
    )


def _eligible(provider, balance: Decimal, minimum: Decimal, blocked: set) -> str:
    """Return "" when the provider can be paid, else the reason code."""
    user = provider.owner_user
    if user is None:
        return "no_user"
    if balance < minimum:
        return "below_minimum"
    if not payouts_allowed(user):
        return "destination_cooldown"
    if user.id in blocked:
        return "reconciliation_mismatch"
    if provider.verification_level not in _required_levels():
        return "verification_level"
    return ""


@transaction.atomic
def build_batch(*, maker=None, currency: str = "EGP") -> tuple[PayoutBatch, dict]:
    from apps.talent.models import Provider

    minimum = FeeSchedule.active().payout_min_amount
    blocked = reconciliation.blocked_provider_ids()
    batch = PayoutBatch.objects.create(
        reference=f"BATCH-{uuid.uuid4().hex[:8].upper()}",
        currency=currency,
        status="draft",
        maker=maker,
    )
    skipped: dict[str, int] = {}
    total = ZERO
    count = 0
    for provider in Provider.objects.select_related("owner_user"):
        user = provider.owner_user
        balance = (
            ledger.account_balance(ledger.PROVIDER_EARNINGS, user=user) if user else ZERO
        )
        if balance <= ZERO:
            continue
        reason = _eligible(provider, balance, minimum, blocked)
        destination = None
        if not reason:
            destination = PayoutDestination.objects.filter(
                user=user, is_active=True, verified=True
            ).first()
            if destination is None:
                reason = "no_destination"
        if reason:
            skipped[reason] = skipped.get(reason, 0) + 1
            continue
        PayoutBatchItem.objects.create(
            batch=batch,
            provider_user=user,
            destination=destination,
            amount=balance,
            currency=currency,
            reference=f"PO-{uuid.uuid4().hex[:10].upper()}",
        )
        total += balance
        count += 1
    batch.total_amount = total
    batch.item_count = count
    batch.save(update_fields=["total_amount", "item_count", "updated_at"])
    audit.record(
        "payout.batch_drafted",
        resource_type="payout_batch",
        resource_id=str(batch.uuid),
        after={"items": count, "total": str(total), "skipped": skipped},
    )
    return batch, skipped


@transaction.atomic
def approve_batch(batch: PayoutBatch, checker) -> PayoutBatch:
    batch = PayoutBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.status != "draft":
        raise BatchError(f"Batch is {batch.status}, only a draft can be approved.")
    if checker is None or not getattr(checker, "is_staff", False):
        raise BatchError("Only staff can approve a payout batch.")
    if batch.maker_id is not None and batch.maker_id == checker.id:
        raise BatchError("The person who made the batch cannot approve it.")
    batch.status = "approved"
    batch.checker = checker
    batch.approved_at = timezone.now()
    batch.save(update_fields=["status", "checker", "approved_at", "updated_at"])
    audit.record("payout.batch_approved", resource_type="payout_batch", resource_id=str(batch.uuid))
    return batch


@transaction.atomic
def export_batch(batch: PayoutBatch) -> str:
    """Produce the bank file and move each payout to in-transit in the ledger. Once only."""
    batch = PayoutBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.status not in ("approved", "exported"):
        raise BatchError(f"Batch is {batch.status}, it must be approved before export.")
    items = list(batch.items.select_related("provider_user", "destination"))
    if batch.status == "approved":
        for item in items:
            # Re-check at export time: a destination change or mismatch since drafting stops it.
            if not payouts_allowed(item.provider_user) or reconciliation.payouts_blocked(
                item.provider_user
            ):
                raise BatchError(f"Payout {item.reference} is blocked now. Cancel and redraft.")
        for item in items:
            ledger.post_payout_in_transit(
                item.reference,
                provider_user=item.provider_user,
                amount=item.amount,
                currency=item.currency,
            )
            item.status = "in_transit"
            item.save(update_fields=["status", "updated_at"])
        batch.status = "exported"
        batch.save(update_fields=["status", "updated_at"])
        audit.record(
            "payout.batch_exported", resource_type="payout_batch", resource_id=str(batch.uuid)
        )
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["reference", "destination_kind", "destination_mask", "amount", "currency"])
    for item in items:
        writer.writerow(
            [
                item.reference,
                item.destination.kind,
                item.destination.display_mask,
                item.amount,
                item.currency,
            ]
        )
    return out.getvalue()


@transaction.atomic
def mark_batch_paid(batch: PayoutBatch) -> PayoutBatch:
    batch = PayoutBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.status != "exported":
        raise BatchError(f"Batch is {batch.status}, only an exported batch can be marked paid.")
    for item in batch.items.select_related("provider_user"):
        ledger.post_payout_confirmed(
            f"{item.reference}-PAID",
            provider_user=item.provider_user,
            amount=item.amount,
            currency=item.currency,
        )
        item.status = "paid"
        item.save(update_fields=["status", "updated_at"])
    batch.status = "paid"
    batch.save(update_fields=["status", "updated_at"])
    emit("payout.batch_paid", "payout_batch", str(batch.uuid), {"total": str(batch.total_amount)})
    audit.record("payout.batch_paid", resource_type="payout_batch", resource_id=str(batch.uuid))
    return batch


@transaction.atomic
def cancel_batch(batch: PayoutBatch) -> PayoutBatch:
    batch = PayoutBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.status not in ("draft", "approved"):
        raise BatchError("Only a draft or approved batch can be cancelled.")
    batch.status = "cancelled"
    batch.save(update_fields=["status", "updated_at"])
    return batch


__all__ = [
    "BatchError",
    "build_batch",
    "approve_batch",
    "export_batch",
    "mark_batch_paid",
    "cancel_batch",
]
