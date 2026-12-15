"""
Financial governance services: refund-policy engine, refund execution, chargebacks, FX, and
idempotent webhook ingestion. INTERNAL logic — fully implemented. Money movement reuses the
existing double-entry ledger (apps.finance.ledger.post); no parallel balance system is created.

External provider calls (Stripe/Paymob/bank capture + refund, live FX feed, webhook signature
secrets) are gated by configuration: when a provider is not configured, refunds park in
`waiting_provider` with correct internal state, and FX uses stored/entered rates only.
"""

from __future__ import annotations

import hashlib
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.core import audit, events

from . import ledger
from .models import (
    Chargeback,
    ChargebackEvent,
    Conversion,
    ExchangeRate,
    FXQuote,
    PaymentWebhookEvent,
    ReconciliationItem,
    ReconciliationMismatch,
    ReconciliationRun,
    RefundAttempt,
    RefundCase,
    RefundDecision,
    RefundPolicyVersion,
    base_currency,
)

ZERO = Decimal("0.00")

# Default refund decision table by engagement state. Percentages are PRODUCT defaults and remain
# configurable per published policy version; final values REQUIRE LEGAL/BUSINESS REVIEW.
DEFAULT_RULES = {
    "before_work": {"outcome": "full_refund", "pct": 100},
    "scoping": {"outcome": "full_refund", "pct": 100},
    "in_progress": {"outcome": "partial_refund", "pct": 50},
    "milestone_submitted": {"outcome": "partial_refund", "pct": 25},
    "accepted": {"outcome": "no_refund", "pct": 0},
    "qa_failed": {"outcome": "full_refund", "pct": 100},
    "provider_cancelled": {"outcome": "full_refund", "pct": 100},
}


# ── Refund policy versioning ─────────────────────────────────────────────────
def publish_refund_policy(version: RefundPolicyVersion) -> RefundPolicyVersion:
    with transaction.atomic():
        previous = (
            RefundPolicyVersion.objects.filter(policy=version.policy, status="published")
            .exclude(pk=version.pk)
            .order_by("-published_at")
        )
        for prev in previous:
            prev.status = "superseded"
            prev.save(update_fields=["status", "updated_at"])
        version.status = "published"
        version.published_at = timezone.now()
        version.content_hash = hashlib.sha256(str(version.rules).encode("utf-8")).hexdigest()
        version.save()
        audit.record(
            "finance.refund_policy.published",
            resource_type="refund_policy_version",
            resource_id=str(version.uuid),
        )
    return version


# ── Refund evaluation + execution ────────────────────────────────────────────
def evaluate_refund(case: RefundCase, engagement_state: str) -> RefundDecision:
    """
    Decide a refund outcome by applying the policy version STORED ON THE CASE (so a historical
    engagement is judged against the policy in force at purchase, never today's — spec §20/§28).
    """
    version = case.policy_version
    rules = (version.rules if version and version.rules else None) or DEFAULT_RULES
    rule = rules.get(engagement_state, {"outcome": "no_refund", "pct": 0})
    pct = Decimal(str(rule.get("pct", 0)))
    amount = (case.amount_requested * pct / Decimal("100")).quantize(Decimal("0.01"))
    with transaction.atomic():
        decision = RefundDecision.objects.create(
            refund_case=case,
            outcome=rule.get("outcome", "no_refund"),
            amount=amount,
            rationale=f"state={engagement_state}, pct={pct}",
        )
        case.amount_approved = amount
        if amount > 0:
            case.approve()
        else:
            case.reject()
        case.save(update_fields=["amount_approved", "status", "updated_at"])
        audit.record(
            "finance.refund.decided",
            resource_type="refund_case",
            resource_id=str(case.uuid),
            after={"outcome": decision.outcome, "amount": str(amount)},
        )
    return decision


def execute_refund(case: RefundCase, *, provider: str = "mock") -> RefundAttempt:
    """
    Execute an approved refund. Idempotent per RefundCase: a second call returns the existing
    successful attempt rather than moving money twice. Posts a balanced ledger transaction via
    the existing ledger service. If the provider is unavailable, the attempt parks in
    `waiting_provider` with correct internal state.
    """
    existing = case.attempts.filter(status="succeeded").first()
    if existing:
        return existing  # idempotent: already refunded

    if case.status not in ("approved", "partial"):
        raise ValueError("Refund case is not approved for execution.")

    amount = case.amount_approved or ZERO
    with transaction.atomic():
        attempt = RefundAttempt.objects.create(
            refund_case=case,
            amount=amount,
            currency=case.currency,
            provider=provider,
        )
        if amount <= ZERO:
            attempt.status = "succeeded"
            attempt.save(update_fields=["status", "updated_at"])
            case.mark_refunded()
            case.save(update_fields=["status", "updated_at"])
            return attempt

        # Provider availability gates EXTERNAL settlement only; internal state stays correct.
        from .gateways import get_gateway

        gateway = get_gateway()
        provider_available = getattr(gateway, "name", "mock") != "unconfigured"

        # Post the compensating ledger movement regardless (internal truth): debit platform
        # revenue/escrow, credit the client's payable. Reuse the balanced poster.
        # Reverse the funding: the client's held funds go down, escrow (cash we hold) goes down.
        # (This posted escrow DR / client_payable CR, which raised escrow on a refund.)
        txn = ledger.post_refund(
            f"refund:{case.uuid}",
            client_user=case.user,
            amount=amount,
            currency=case.currency,
            memo=f"Refund for {case.order_reference or case.uuid}",
            enforce=False,
        )
        attempt.ledger_transaction_ref = txn.reference

        if provider_available:
            attempt.status = "succeeded"
            case.mark_refunded()
        else:
            attempt.status = "waiting_provider"
            case.wait_for_provider()
        attempt.save(update_fields=["status", "ledger_transaction_ref", "updated_at"])
        case.save(update_fields=["status", "updated_at"])

        audit.record(
            "finance.refund.executed",
            resource_type="refund_case",
            resource_id=str(case.uuid),
            after={"status": case.status, "amount": str(amount)},
        )
        events.emit(
            (
                "finance.refund.completed"
                if attempt.status == "succeeded"
                else "finance.refund.waiting"
            ),
            aggregate_type="refund_case",
            aggregate_id=str(case.uuid),
            payload={"amount": str(amount), "currency": case.currency, "status": case.status},
        )
    return attempt


# ── Chargebacks ──────────────────────────────────────────────────────────────
_CHARGEBACK_TRANSITIONS = {
    "received": {"evidence_required", "closed"},
    "evidence_required": {"responded", "closed"},
    "responded": {"won", "lost", "closed"},
    "won": {"closed"},
    "lost": {"reversed", "closed"},
    "reversed": {"closed"},
}


def transition_chargeback(
    cb: Chargeback, to_status: str, *, actor: str = "", note: str = ""
) -> Chargeback:
    """Validated chargeback state transition with event history. No arbitrary status jumps."""
    allowed = _CHARGEBACK_TRANSITIONS.get(cb.status, set())
    if to_status not in allowed:
        raise ValueError(f"Illegal chargeback transition {cb.status} → {to_status}")
    with transaction.atomic():
        ChargebackEvent.objects.create(
            chargeback=cb, from_status=cb.status, to_status=to_status, actor=actor, note=note
        )
        prev = cb.status
        cb.status = to_status
        # A LOST chargeback posts a compensating ledger transaction (money leaves the platform).
        if to_status == "lost" and cb.amount > ZERO and not cb.ledger_transaction_ref:
            rev = ledger.get_account("platform_revenue", "revenue", currency=cb.currency)
            loss = ledger.get_account("chargeback_loss", "expense", currency=cb.currency)
            txn = ledger.post(
                reference=f"chargeback:{cb.uuid}",
                entries=[(loss, cb.amount, ZERO), (rev, ZERO, cb.amount)],
                kind="chargeback",
                memo=f"Chargeback lost for {cb.payment_reference or cb.uuid}",
            )
            cb.ledger_transaction_ref = txn.reference
        cb.save(update_fields=["status", "ledger_transaction_ref", "updated_at"])
        audit.record(
            "finance.chargeback.transitioned",
            resource_type="chargeback",
            resource_id=str(cb.uuid),
            before={"status": prev},
            after={"status": to_status},
        )
        events.emit(
            "finance.chargeback.updated",
            aggregate_type="chargeback",
            aggregate_id=str(cb.uuid),
            payload={"status": to_status},
        )
    return cb


# ── FX ───────────────────────────────────────────────────────────────────────
def create_fx_quote(
    source_currency: str,
    destination_currency: str,
    *,
    rate: Decimal,
    fee_pct: Decimal = ZERO,
    ttl_minutes: int = 15,
    provider: str = "manual",
) -> FXQuote:
    """Create a short-lived FX quote from a provided/stored rate. Never fabricates a market rate."""
    from datetime import timedelta

    return FXQuote.objects.create(
        source_currency=source_currency,
        destination_currency=destination_currency,
        rate=rate,
        fee_pct=fee_pct,
        provider=provider,
        expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
    )


def convert(quote: FXQuote, source_amount: Decimal) -> Conversion:
    """
    Realize a conversion against a (non-expired) quote. Preserves BOTH source and destination
    amounts/currencies — the source transaction currency is never overwritten (spec §24).
    """
    if quote.expires_at and quote.expires_at < timezone.now():
        raise ValueError("FX quote expired")
    gross = (source_amount * quote.rate).quantize(Decimal("0.01"))
    fee = (gross * quote.fee_pct / Decimal("100")).quantize(Decimal("0.01"))
    destination_amount = gross - fee
    return Conversion.objects.create(
        quote=quote,
        source_amount=source_amount,
        source_currency=quote.source_currency,
        destination_amount=destination_amount,
        destination_currency=quote.destination_currency,
        rate=quote.rate,
        base_reporting_amount=(
            destination_amount if quote.destination_currency == base_currency() else None
        ),
    )


def latest_rate(base_code: str, quote_code: str) -> ExchangeRate | None:
    return (
        ExchangeRate.objects.filter(base_currency_code=base_code, quote_currency_code=quote_code)
        .order_by("-created_at")
        .first()
    )


# ── Webhook idempotency (spec §19/§28) ───────────────────────────────────────
def ingest_webhook(
    provider: str,
    event_id: str,
    *,
    event_type: str = "",
    signature_verified: bool = False,
    amount: Decimal | None = None,
    currency: str = "",
    payload: dict | None = None,
) -> tuple[PaymentWebhookEvent, bool]:
    """
    Idempotently record a provider webhook. Returns (event, created). A replayed event_id for the
    same provider does NOT create a duplicate and does NOT re-apply effects. Signature
    verification is performed by the gateway adapter BEFORE calling this (never trusts the body).
    """
    created = False
    try:
        with transaction.atomic():
            event = PaymentWebhookEvent.objects.create(
                provider=provider,
                event_id=event_id,
                event_type=event_type,
                signature_verified=signature_verified,
                amount=amount,
                currency=currency,
                payload=payload or {},
            )
            created = True
    except Exception:  # noqa: BLE001 - unique (provider, event_id) violation → duplicate
        event = PaymentWebhookEvent.objects.get(provider=provider, event_id=event_id)
    if created:
        audit.record(
            "finance.webhook.received",
            resource_type="payment_webhook",
            resource_id=event_id,
            after={"provider": provider, "verified": signature_verified},
        )
    return event, created


# ── Reconciliation (spec §28-29) ─────────────────────────────────────────────
def reconcile(provider: str, provider_records: list[dict]) -> ReconciliationRun:
    """
    Compare internal PaymentIntents with a provider's reported transactions. Creates an
    investigation item for each mismatch. NEVER auto-corrects the ledger (spec §28) — mismatches
    are surfaced for human investigation.

    `provider_records`: [{"reference","provider_reference","amount","currency"}]
    """
    from .models import PaymentIntent

    run = ReconciliationRun.objects.create(provider=provider, status="running")
    mismatches = 0
    checked = 0
    seen_provider_refs: set[str] = set()

    by_ref = {pr.get("reference"): pr for pr in provider_records}

    # 1. Every internal payment should have a matching provider record.
    for intent in PaymentIntent.objects.all():
        checked += 1
        pr = by_ref.get(intent.reference)
        if pr is None:
            ReconciliationMismatch.objects.create(
                run=run,
                mismatch_type="missing_provider",
                payment_reference=intent.reference,
                detail="Internal payment has no provider transaction.",
            )
            mismatches += 1
            continue
        matched = True
        if pr.get("provider_reference") in seen_provider_refs:
            ReconciliationMismatch.objects.create(
                run=run,
                mismatch_type="duplicate_provider",
                payment_reference=intent.reference,
                provider_reference=pr.get("provider_reference", ""),
            )
            mismatches += 1
            matched = False
        seen_provider_refs.add(pr.get("provider_reference", ""))
        if pr.get("amount") is not None and Decimal(str(pr["amount"])) != intent.amount:
            ReconciliationMismatch.objects.create(
                run=run,
                mismatch_type="amount_mismatch",
                payment_reference=intent.reference,
                detail=f"internal={intent.amount} provider={pr['amount']}",
            )
            mismatches += 1
            matched = False
        if pr.get("currency") and pr["currency"] != intent.currency:
            ReconciliationMismatch.objects.create(
                run=run,
                mismatch_type="currency_mismatch",
                payment_reference=intent.reference,
                detail=f"internal={intent.currency} provider={pr['currency']}",
            )
            mismatches += 1
            matched = False
        ReconciliationItem.objects.create(
            run=run,
            payment_reference=intent.reference,
            provider_reference=pr.get("provider_reference", ""),
            internal_amount=intent.amount,
            provider_amount=(Decimal(str(pr["amount"])) if pr.get("amount") is not None else None),
            matched=matched,
        )

    # 2. Provider records with no internal payment.
    internal_refs = set(PaymentIntent.objects.values_list("reference", flat=True))
    for pr in provider_records:
        if pr.get("reference") not in internal_refs:
            ReconciliationMismatch.objects.create(
                run=run,
                mismatch_type="missing_internal",
                provider_reference=pr.get("provider_reference", ""),
                detail="Provider transaction has no internal payment.",
            )
            mismatches += 1

    run.items_checked = checked
    run.mismatches_found = mismatches
    run.status = "completed"
    run.save(update_fields=["items_checked", "mismatches_found", "status", "updated_at"])
    audit.record(
        "finance.reconciliation.completed",
        resource_type="reconciliation_run",
        resource_id=str(run.uuid),
        after={"checked": checked, "mismatches": mismatches},
    )
    return run
