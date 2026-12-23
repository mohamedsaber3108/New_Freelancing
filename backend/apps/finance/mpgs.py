"""
MPGS adapter: Mastercard Payment Gateway Services, Bank of Alexandria (Egypt).
Selected only with PAYMENT_GATEWAY=mpgs (or a PaymentProviderConfig row for the currency). The
default stays `mock`.

What this adapter claims, and where it comes from. The shapes below follow the Mastercard Gateway
REST API (version 100) as described in the public documentation and in spec 06. Nothing here was
run against a gateway: the bank's test merchant is not available yet. The first run is the
checklist in docs/payments-mpgs-test.md.

  create checkout   POST {base}/session                         apiOperation=INITIATE_CHECKOUT
  retrieve order    GET  {base}/order/{order id}
  refund            PUT  {base}/order/{order id}/transaction/{txn id}   apiOperation=REFUND
  void / capture    PUT  {base}/order/{order id}/transaction/{txn id}   apiOperation=VOID|CAPTURE
  notification      header X-Notification-Secret (shared secret) and X-Notification-ID (unique)
  base              https://{MPGS_GATEWAY_HOST}/api/rest/version/{MPGS_API_VERSION}/merchant/{id}
  auth              HTTP Basic  merchant.{MPGS_MERCHANT_ID} : {MPGS_API_PASSWORD}

Card data never reaches our servers: the buyer pays on the gateway's Hosted Checkout page. The
order id at the gateway is our PaymentIntent.uuid, so one gateway order is exactly one intent.
Every call has a timeout and goes through a circuit breaker. A missing setting raises
MpgsNotConfigured. A success is never invented: only a Retrieve Order that says SUCCESS and
shows the full amount captured (or authorised, in AUTHORIZE mode) settles an intent. A return
page indicator or a notification alone never does.

shortcut: the successIndicator and session id are kept in PaymentIntent.provider_data (JSON,
never returned by an API or logged); there is no encrypted field in this code base yet. Move
them to one when a field encryption helper exists.
"""

from __future__ import annotations

import hmac
import logging
import uuid as uuidlib
from decimal import Decimal, InvalidOperation

import httpx
from django.conf import settings
from django.db import transaction

from apps.core import audit
from apps.core.events import emit
from apps.engine.breaker import CircuitBreaker

from . import commerce
from .gateways import PaymentGateway
from .models import OPEN_INTENT_STATUSES, PaymentIntent, PaymentStatus, ReconciliationMismatch

logger = logging.getLogger(__name__)

CENT = Decimal("0.01")


class MpgsError(RuntimeError):
    """The gateway refused or failed. Not a success."""


class MpgsNotConfigured(MpgsError):
    """A required setting is missing."""


class MpgsOrderNotFound(MpgsError):
    """The gateway has no such order: no payment was attempted on that session."""


def _money(value) -> str:
    return format(Decimal(value).quantize(CENT), "f")


def _dec(value) -> Decimal | None:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


class MpgsGateway(PaymentGateway):
    name = "mpgs"

    # ── config (read at call time so override_settings and env changes are respected) ──
    def _setting(self, key: str) -> str:
        value = getattr(settings, key, "") or ""
        if not value:
            raise MpgsNotConfigured(f"{key} is not set.")
        return value

    @property
    def host(self) -> str:
        return self._setting("MPGS_GATEWAY_HOST")

    @property
    def notification_secret(self) -> str:
        return getattr(settings, "MPGS_NOTIFICATION_SECRET", "") or ""

    @property
    def operation(self) -> str:
        return getattr(settings, "MPGS_INTERACTION_OPERATION", "PURCHASE") or "PURCHASE"

    @property
    def base(self) -> str:
        return (
            f"https://{self.host}/api/rest/version/{self._setting('MPGS_API_VERSION')}"
            f"/merchant/{self._setting('MPGS_MERCHANT_ID')}"
        )

    @property
    def script_url(self) -> str:
        return f"https://{self.host}/static/checkout/checkout.min.js"

    # ── http ──
    def _request(self, method: str, path: str, *, json: dict | None = None) -> dict:
        url = f"{self.base}{path}"
        auth = (f"merchant.{self._setting('MPGS_MERCHANT_ID')}", self._setting("MPGS_API_PASSWORD"))
        timeout = getattr(settings, "MPGS_TIMEOUT_SECONDS", 10)

        def send():
            resp = httpx.request(method, url, json=json, auth=auth, timeout=timeout)
            if resp.status_code >= 500:  # only gateway trouble trips the breaker
                raise MpgsError(f"MPGS answered {resp.status_code}")
            return resp.status_code, resp

        try:
            status, resp = CircuitBreaker("mpgs").call(send)
        except httpx.HTTPError as exc:
            raise MpgsError(f"MPGS request failed: {type(exc).__name__}") from exc
        try:
            body = resp.json()
        except ValueError:
            body = None
        if status == 404:
            raise MpgsOrderNotFound("MPGS has no such order.")
        if status >= 400 or not isinstance(body, dict):
            cause = ((body or {}).get("error") or {}).get("cause") if isinstance(body, dict) else ""
            raise MpgsError(f"MPGS answered {status} {cause or ''}".strip())
        return body

    # ── checkout ──
    def return_url(self, intent: PaymentIntent) -> str:
        base = getattr(settings, "PAYMENT_RETURN_URL", "") or ""
        if not base:
            raise MpgsNotConfigured("PAYMENT_RETURN_URL is not set.")
        return f"{base}{'&' if '?' in base else '?'}intent={intent.uuid}"

    def create_checkout(self, intent: PaymentIntent) -> dict:
        """Open a Hosted Checkout session. Returns {session_id, success_indicator}."""
        order = {
            "id": str(intent.uuid),
            "amount": _money(intent.amount),
            "currency": intent.currency,
            "description": f"USAM payment {intent.reference}"[:127],
        }
        notify = getattr(settings, "PAYMENT_NOTIFICATION_URL", "") or ""
        if notify:
            order["notificationUrl"] = notify
        body = {
            "apiOperation": "INITIATE_CHECKOUT",
            "interaction": {
                "operation": self.operation,
                "merchant": {"name": getattr(settings, "MPGS_MERCHANT_NAME", "") or "USAM"},
                "returnUrl": self.return_url(intent),
            },
            "order": order,
        }
        data = self._request("POST", "/session", json=body)
        session_id = (data.get("session") or {}).get("id")
        indicator = data.get("successIndicator")
        if data.get("result") != "SUCCESS" or not session_id or not indicator:
            raise MpgsError("MPGS did not open a checkout session")
        return {"session_id": session_id, "success_indicator": indicator}

    def charge(self, intent: PaymentIntent) -> PaymentIntent:
        """Open the session. The buyer pays on the gateway's page; the intent stays PROCESSING."""
        from .funding import CurrencyNotSupported, PaymentProviderUnavailable

        enabled = [c.upper() for c in getattr(settings, "MPGS_CURRENCIES", ["EGP"])]
        if (intent.currency or "").upper() not in enabled:
            raise CurrencyNotSupported(
                f"MPGS is not enabled for {intent.currency}; enabled: {', '.join(enabled)}."
            )
        try:
            session = self.create_checkout(intent)
        except MpgsError as exc:
            logger.warning("mpgs checkout failed for %s: %s", intent.reference, exc)
            raise PaymentProviderUnavailable() from None
        intent.gateway = self.name
        intent.gateway_ref = str(intent.uuid)  # the order id at the gateway
        intent.provider_data = {
            **intent.provider_data,
            "mpgs_session_id": session["session_id"],
            "mpgs_success_indicator": session["success_indicator"],
        }
        intent.save(update_fields=["gateway", "gateway_ref", "provider_data", "updated_at"])
        return intent

    def checkout_info(self, intent: PaymentIntent) -> dict | None:
        """What the browser needs to open Hosted Checkout. Never the success indicator."""
        session_id = (intent.provider_data or {}).get("mpgs_session_id")
        if intent.gateway != self.name or not session_id:
            return None
        return {
            "provider": self.name,
            "url": "",
            "clientSecret": "",
            "publicKey": "",
            "sessionId": session_id,
            "scriptUrl": self.script_url,
        }

    def indicator_matches(self, intent: PaymentIntent, result_indicator: str) -> bool:
        stored = (intent.provider_data or {}).get("mpgs_success_indicator") or ""
        if not stored or not result_indicator or not isinstance(result_indicator, str):
            return False
        return hmac.compare_digest(stored.encode(), result_indicator.encode())

    # ── notifications ──
    def verify_webhook(self, headers) -> bool:
        """Constant-time check of X-Notification-Secret. An empty secret never passes."""
        secret = self.notification_secret
        got = {str(k).lower(): v for k, v in dict(headers or {}).items()}.get(
            "x-notification-secret", ""
        )
        if not secret or not got:
            return False
        return hmac.compare_digest(str(got).encode(), secret.encode())

    # ── read ──
    def retrieve_order(self, intent: PaymentIntent) -> dict:
        """The source of truth: result, status, amount, currency, totalCapturedAmount, ..."""
        return self._request("GET", f"/order/{intent.uuid}")

    # ── refund / void / capture (the caller posts the ledger entry and moves the state) ──
    def _transaction(self, intent: PaymentIntent, attempt_id, body: dict) -> dict:
        txn_id = str(attempt_id or uuidlib.uuid4())
        data = self._request("PUT", f"/order/{intent.uuid}/transaction/{txn_id}", json=body)
        if data.get("result") != "SUCCESS":
            raise MpgsError(f"MPGS {body['apiOperation']} was not successful")
        return data

    def refund(self, intent: PaymentIntent, amount: Decimal, attempt_id=None) -> PaymentIntent:
        """`attempt_id` is our own id for this refund attempt. The same id sent again is the
        same transaction at the gateway, so a retry cannot refund twice."""
        self._transaction(
            intent,
            attempt_id,
            {
                "apiOperation": "REFUND",
                "transaction": {"amount": _money(amount), "currency": intent.currency},
            },
        )
        return intent

    def capture(self, intent: PaymentIntent, amount: Decimal | None = None, attempt_id=None):
        """AUTHORIZE mode only: take the money that was authorised."""
        self._transaction(
            intent,
            attempt_id,
            {
                "apiOperation": "CAPTURE",
                "transaction": {
                    "amount": _money(amount if amount is not None else intent.amount),
                    "currency": intent.currency,
                },
            },
        )
        return intent

    def void(self, intent: PaymentIntent, attempt_id=None) -> PaymentIntent:
        """AUTHORIZE mode only: cancel an authorisation that was not captured."""
        target = None
        for entry in self.retrieve_order(intent).get("transaction") or []:
            inner = entry.get("transaction") or {}
            if entry.get("result") == "SUCCESS" and inner.get("type") == "AUTHORIZATION":
                target = inner.get("id")
        if not target:
            raise MpgsError("No authorisation to void on this order.")
        self._transaction(
            intent,
            attempt_id,
            {"apiOperation": "VOID", "transaction": {"targetTransactionId": str(target)}},
        )
        return intent


# ── Deciding from a Retrieve Order answer ─────────────────────────────────────
def assess(intent: PaymentIntent, order: dict, operation: str | None = None) -> str:
    """Name what a Retrieve Order answer means for this intent.

    paid      result SUCCESS, the full amount captured (authorised, in AUTHORIZE mode), and
              amount and currency are ours
    mismatch  money moved but not the amount and currency we asked for
    declined  the gateway says the attempt failed (the buyer may still try again)
    pending   nothing final yet
    """
    op = operation or getattr(settings, "MPGS_INTERACTION_OPERATION", "PURCHASE")
    key = "totalCapturedAmount" if op == "PURCHASE" else "totalAuthorizedAmount"
    result = str(order.get("result") or "").upper()
    status = str(order.get("status") or "").upper()
    moved = _dec(order.get(key)) or Decimal("0")
    if result == "SUCCESS" and moved > 0:
        same = (
            _dec(order.get("amount")) == intent.amount
            and moved == intent.amount
            and str(order.get("currency") or "").upper() == intent.currency.upper()
        )
        return "paid" if same else "mismatch"
    if result == "FAILURE" or status in ("FAILED", "CANCELLED", "EXPIRED"):
        return "declined"
    return "pending"


def _open_mismatch_exists(intent: PaymentIntent) -> bool:
    return ReconciliationMismatch.objects.filter(
        payment_reference=intent.reference, status__in=["open", "investigating"]
    ).exists()


@transaction.atomic
def apply_order(intent: PaymentIntent, order: dict, *, final: bool = False) -> str:
    """Apply one Retrieve Order answer to its intent. Safe to run any number of times, from the
    return page, the notification engine and the poller: settlement goes through
    `commerce.settle_intent`, which funds once.

    A decline does not fail the intent by itself, because Hosted Checkout lets the buyer try
    another card on the same order. Only `final=True` (the poller, after MPGS_ABANDON_AFTER_MINUTES)
    fails it. Nothing but a verified full capture ever funds anything.

    Returns: succeeded, failed, declined, pending, needs_review, already_settled, refunded.
    """
    locked = PaymentIntent.objects.select_for_update().get(pk=intent.pk)
    verdict = assess(locked, order)
    if locked.status == PaymentStatus.REFUNDED:
        return "refunded"
    if locked.status == PaymentStatus.NEEDS_REVIEW:
        return "needs_review"
    if verdict == "paid":
        if locked.status == PaymentStatus.FAILED:  # money arrived for a payment we gave up on
            if not _open_mismatch_exists(locked):
                commerce._flag_for_review(locked, "MPGS captured a payment that was marked failed.")
            return "needs_review"
        was_open = locked.status in OPEN_INTENT_STATUSES
        commerce.settle_intent(locked, PaymentStatus.SUCCEEDED)
        locked.refresh_from_db()
        if locked.status != PaymentStatus.SUCCEEDED:
            return "needs_review"
        if was_open:
            emit("payment.succeeded", "payment_intent", str(locked.uuid), {})
            return "succeeded"
        return "already_settled"
    if locked.status not in OPEN_INTENT_STATUSES:
        return "already_settled" if locked.status == PaymentStatus.SUCCEEDED else "failed"
    if verdict == "mismatch":
        commerce._flag_for_review(
            locked,
            f"MPGS order amount={order.get('amount')} {order.get('currency')} "
            f"captured={order.get('totalCapturedAmount')} vs "
            f"ours={locked.amount} {locked.currency}",
        )
        return "needs_review"
    if verdict == "declined":
        if not final:
            return "declined"
        commerce.settle_intent(locked, PaymentStatus.FAILED)
        emit("payment.failed", "payment_intent", str(locked.uuid), {})
        audit.record(
            "payment.mpgs_failed",
            resource_type="payment_intent",
            resource_id=str(locked.uuid),
            after={"status": str(order.get("status") or "")[:32]},
        )
        return "failed"
    return "pending"
