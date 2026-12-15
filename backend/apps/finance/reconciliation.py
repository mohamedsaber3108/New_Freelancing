"""
Daily reconciliation (spec 06 task 9): provider transaction vs PaymentIntent vs ledger.

shortcut: Paymob's settlement-report API is not confirmed, so the provider side is read one
transaction at a time with the inquiry call (`PaymobGateway.inquire`) for every intent from the
last `days` days that has a transaction id. Move to a settlement report when one is confirmed.

The ledger is never corrected here. A mismatch is an open `ReconciliationMismatch` plus an
`finance.reconciliation.mismatch` event for finance staff. While one is open, payouts to the people
it touches are blocked (`blocked_provider_ids`).
"""

from __future__ import annotations

import logging
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.core import audit
from apps.core.events import emit

from . import gateways
from .models import (
    LedgerEntry,
    PaymentIntent,
    PaymentStatus,
    ReconciliationItem,
    ReconciliationMismatch,
    ReconciliationRun,
)

logger = logging.getLogger(__name__)


def _ledger_amount(intent: PaymentIntent) -> Decimal | None:
    """The escrow debit posted for this intent, or None when nothing is posted."""
    kind = "link_payment" if intent.payment_link_id else "escrow"
    entries = LedgerEntry.objects.filter(
        transaction__kind=kind, transaction__reference=intent.reference, account__code="escrow"
    )
    if not entries.exists():
        return None
    return sum((e.debit for e in entries), Decimal("0.00"))


def _mismatch(run, kind: str, intent: PaymentIntent, detail: str) -> None:
    ReconciliationMismatch.objects.create(
        run=run,
        mismatch_type=kind,
        payment_reference=intent.reference,
        provider_reference=intent.gateway_ref,
        detail=detail[:255],
    )
    emit(
        "finance.reconciliation.mismatch",
        "payment_intent",
        str(intent.uuid),
        {"type": kind, "reference": intent.reference},
    )


def _already_open(intent: PaymentIntent, kind: str) -> bool:
    return ReconciliationMismatch.objects.filter(
        payment_reference=intent.reference, mismatch_type=kind, status__in=["open", "investigating"]
    ).exists()


@transaction.atomic
def reconcile_paymob(*, days: int = 3, gateway=None) -> ReconciliationRun:
    gateway = gateway or gateways.get_gateway("paymob")
    since = timezone.now() - timedelta(days=days)
    run = ReconciliationRun.objects.create(provider="paymob", status="running")
    checked = found = 0
    intents = PaymentIntent.objects.filter(gateway="paymob", created_at__gte=since)
    for intent in intents:
        checked += 1
        problems: list[tuple[str, str]] = []
        provider_amount = None
        if (intent.provider_data or {}).get("transaction_id"):
            try:
                txn = gateway.inquire(intent)
            except Exception as exc:  # noqa: BLE001 - one bad lookup must not stop the run
                logger.warning("reconcile inquiry failed for %s: %s", intent.reference, exc)
                problems.append(("missing_provider", "Provider lookup failed."))
                txn = None
            if txn is not None:
                cents = txn.get("amount_cents")
                provider_amount = Decimal(int(cents)) / 100 if cents is not None else None
                paid = bool(txn.get("success")) and not txn.get("pending")
                paid = paid and not txn.get("is_voided") and not txn.get("is_refunded")
                if provider_amount is not None and provider_amount != intent.amount:
                    problems.append(
                        ("amount_mismatch", f"internal={intent.amount} provider={provider_amount}")
                    )
                if str(txn.get("currency") or intent.currency).upper() != intent.currency.upper():
                    problems.append(("currency_mismatch", f"provider={txn.get('currency')}"))
                if paid != (intent.status == PaymentStatus.SUCCEEDED):
                    problems.append(
                        (
                            "status_mismatch",
                            f"provider paid={paid} internal={intent.status}",
                        )
                    )
        if intent.status == PaymentStatus.SUCCEEDED:
            posted = _ledger_amount(intent)
            if posted is None:
                problems.append(("missing_internal", "Payment succeeded but no ledger posting."))
            elif posted != intent.amount:
                problems.append(("amount_mismatch", f"ledger={posted} payment={intent.amount}"))
        for kind, detail in problems:
            if not _already_open(intent, kind):
                _mismatch(run, kind, intent, detail)
            found += 1
        ReconciliationItem.objects.create(
            run=run,
            payment_reference=intent.reference,
            provider_reference=intent.gateway_ref,
            internal_amount=intent.amount,
            provider_amount=provider_amount,
            matched=not problems,
        )
    run.items_checked = checked
    run.mismatches_found = found
    run.status = "completed"
    run.save(update_fields=["items_checked", "mismatches_found", "status", "updated_at"])
    audit.record(
        "finance.reconciliation.completed",
        resource_type="reconciliation_run",
        resource_id=str(run.uuid),
        after={"checked": checked, "mismatches": found},
    )
    return run


@transaction.atomic
def reconcile_settlement_report(rows: list[dict], *, provider: str = "paymob") -> ReconciliationRun:
    """Compare a provider settlement report with our payments (spec 06 req 6.1).

    `rows` is the parsed report, one dict per provider transaction with `transaction_id`,
    `amount_cents`, `currency` and `success`. The provider's file format is not confirmed, so
    parsing it into these keys is the caller's job (`parse_settlement_csv` reads a plain CSV with
    those column names). Each row is matched to a PaymentIntent by the stored transaction id.
    Mismatch kinds: a row we have no payment for (missing_internal), amount, currency or status
    that differ, and a succeeded payment in the report's window that the report does not list
    (missing_provider). Open mismatches are not repeated, and each new one emits
    `finance.reconciliation.mismatch` for finance staff."""
    run = ReconciliationRun.objects.create(provider=provider, status="running")
    by_txn = {
        str((i.provider_data or {}).get("transaction_id")): i
        for i in PaymentIntent.objects.filter(gateway=provider).exclude(provider_data={})
        if (i.provider_data or {}).get("transaction_id")
    }
    seen: set[str] = set()
    found = 0

    def flag(intent, kind, detail, provider_ref=""):
        nonlocal found
        found += 1
        if intent is not None and _already_open(intent, kind):
            return
        if intent is None:
            ReconciliationMismatch.objects.create(
                run=run, mismatch_type=kind, provider_reference=provider_ref, detail=detail[:255]
            )
            emit("finance.reconciliation.mismatch", "provider_txn", provider_ref, {"type": kind})
        else:
            _mismatch(run, kind, intent, detail)

    for row in rows:
        txn_id = str(row.get("transaction_id", ""))
        seen.add(txn_id)
        intent = by_txn.get(txn_id)
        if intent is None:
            flag(None, "missing_internal", f"provider transaction {txn_id} has no payment", txn_id)
            continue
        cents = row.get("amount_cents")
        if cents is not None and Decimal(int(cents)) / 100 != intent.amount:
            flag(intent, "amount_mismatch", f"internal={intent.amount} report={cents}")
        if str(row.get("currency") or intent.currency).upper() != intent.currency.upper():
            flag(intent, "currency_mismatch", f"report={row.get('currency')}")
        if bool(row.get("success")) != (intent.status == PaymentStatus.SUCCEEDED):
            flag(intent, "status_mismatch", f"report success={row.get('success')}")
    for txn_id, intent in by_txn.items():
        if txn_id not in seen and intent.status == PaymentStatus.SUCCEEDED:
            flag(intent, "missing_provider", "succeeded payment is not in the settlement report")
    run.items_checked = len(rows)
    run.mismatches_found = found
    run.status = "completed"
    run.save(update_fields=["items_checked", "mismatches_found", "status", "updated_at"])
    return run


def parse_settlement_csv(text: str) -> list[dict]:
    """Read a CSV with the columns transaction_id, amount_cents, currency, success."""
    import csv
    import io

    out = []
    for r in csv.DictReader(io.StringIO(text)):
        out.append(
            {
                "transaction_id": (r.get("transaction_id") or "").strip(),
                "amount_cents": int(r["amount_cents"]) if r.get("amount_cents") else None,
                "currency": (r.get("currency") or "").strip(),
                "success": str(r.get("success", "")).strip().lower() in ("true", "1", "yes"),
            }
        )
    return out


def blocked_provider_ids() -> set:
    """User ids whose payouts are blocked: they earn from a payment with an open mismatch."""
    from apps.engagement.models import Milestone

    refs = ReconciliationMismatch.objects.filter(status__in=["open", "investigating"]).exclude(
        payment_reference=""
    )
    refs = list(refs.values_list("payment_reference", flat=True))
    if not refs:
        return set()
    blocked: set = set()
    for intent in PaymentIntent.objects.filter(reference__in=refs).select_related(
        "order", "payment_link"
    ):
        if intent.payment_link_id:
            blocked.add(intent.payment_link.owner_id)
        if intent.milestone_uuid:
            ms = (
                Milestone.objects.filter(uuid=intent.milestone_uuid)
                .select_related("project__provider")
                .first()
            )
            if ms and ms.project.provider and ms.project.provider.owner_user_id:
                blocked.add(ms.project.provider.owner_user_id)
        if intent.order_id:
            for project in intent.order.projects.select_related("provider"):
                if project.provider and project.provider.owner_user_id:
                    blocked.add(project.provider.owner_user_id)
    return blocked


def payouts_blocked(user) -> bool:
    return user.id in blocked_provider_ids()
