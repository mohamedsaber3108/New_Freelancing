"""
Paymob adapter (Egypt). Selected only with PAYMENT_GATEWAY=paymob. The default stays `mock`.

What this adapter claims, and where it comes from. developers.paymob.com is a JavaScript page that
could not be read from the build host, so the shapes below follow Paymob's own public GitHub
integration guide (PaymobAccept/Paymob-AI-Integration-Skill, universal-prompt.md) and a
community write-up of the callback signature. Nothing here was run against a Paymob account.
Confirm each call in the Paymob sandbox with docs/payments-sandbox.md before real use.

  create intention   POST {base}/v1/intention/            header  Authorization: Token {secret}
  checkout           {base}/unifiedcheckout/?publicKey=..&clientSecret=..   (hosted page)
  refund             POST {base}/api/acceptance/void_refund/refund   {transaction_id, amount_cents}
  void               POST {base}/api/acceptance/void_refund/void     {transaction_id}
  inquiry            POST {base}/api/auth/tokens {api_key} -> token;
                     GET  {base}/api/acceptance/transactions/{id}?token=..
  callback HMAC      SHA-512 over 20 transaction fields in a fixed order, sent as the `hmac`
                     query parameter. Booleans are lowercase true/false.

Not claimed: any payout, split, subscription, saved-card or auth/capture feature. Card data never
reaches our servers (the buyer pays on Paymob's page). Every call has a timeout and goes through
a circuit breaker. A missing key raises PaymobNotConfigured. A success is never invented: the
intent stays PROCESSING until a verified callback or a successful inquiry says otherwise.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
from decimal import Decimal
from urllib.parse import urlencode

import httpx
from django.conf import settings

from apps.engine.breaker import CircuitBreaker

from .gateways import PaymentGateway
from .models import PaymentIntent

logger = logging.getLogger(__name__)

# Order is part of the signature. Do not sort or reorder.
HMAC_FIELDS = (
    "amount_cents",
    "created_at",
    "currency",
    "error_occured",
    "has_parent_transaction",
    "id",
    "integration_id",
    "is_3d_secure",
    "is_auth",
    "is_capture",
    "is_refunded",
    "is_standalone_payment",
    "is_voided",
    "order.id",
    "owner",
    "pending",
    "source_data.pan",
    "source_data.sub_type",
    "source_data.type",
    "success",
)


class PaymobError(RuntimeError):
    """The provider refused or failed. Not a success."""


class PaymobNotConfigured(PaymobError):
    """A required key or id is missing."""


class PaymobCurrencyNotEnabled(PaymobError):
    """The payment is in a currency the Paymob account is not set up for."""


class PaymobBillingDataMissing(PaymobError):
    """Paymob needs a real phone number for the buyer."""


def minor_units(amount: Decimal) -> int:
    return int((Decimal(amount) * Decimal("100")).to_integral_value())


def _dig(obj: dict, path: str):
    cur = obj
    for part in path.split("."):
        cur = cur.get(part) if isinstance(cur, dict) else None
    return cur


def _text(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return "" if value is None else str(value)


def hmac_string(obj: dict) -> str:
    return "".join(_text(_dig(obj, f)) for f in HMAC_FIELDS)


def compute_hmac(obj: dict, secret: str) -> str:
    return hmac.new(secret.encode(), hmac_string(obj).encode(), hashlib.sha512).hexdigest()


def verify_hmac(obj: dict, received: str, secret: str) -> bool:
    """Constant-time check. An empty secret or signature never passes."""
    if not secret or not received or not isinstance(obj, dict):
        return False
    return hmac.compare_digest(compute_hmac(obj, secret).encode(), str(received).lower().encode())


def event_state(obj: dict) -> str:
    """Name the callback for the idempotency key: the same transaction can call back again."""
    if obj.get("is_voided"):
        return "voided"
    if obj.get("is_refunded"):
        return "refunded"
    if obj.get("is_auth") or obj.get("is_capture"):
        return "auth"
    if obj.get("pending"):
        return "pending"
    return "success" if obj.get("success") else "failed"


class PaymobGateway(PaymentGateway):
    name = "paymob"

    # ── config (read at call time so override_settings and env changes are respected) ──
    @property
    def base(self) -> str:
        return (getattr(settings, "PAYMOB_BASE_URL", "") or "https://accept.paymob.com").rstrip("/")

    def _secret_key(self) -> str:
        key = getattr(settings, "PAYMOB_SECRET_KEY", "") or ""
        if not key:
            raise PaymobNotConfigured("PAYMOB_SECRET_KEY is not set.")
        return key

    @property
    def hmac_secret(self) -> str:
        return getattr(settings, "PAYMOB_HMAC_SECRET", "") or ""

    def integration_id(self, method: str) -> int:
        raw = getattr(settings, "PAYMOB_INTEGRATION_IDS", "") or ""
        ids = dict(p.split(":", 1) for p in raw.split(",") if ":" in p)
        try:
            return int(ids[method])
        except (KeyError, ValueError):
            raise PaymobNotConfigured(f"No Paymob integration id for method {method!r}.") from None

    # ── http ──
    def _request(self, method: str, path: str, **kwargs) -> dict:
        timeout = getattr(settings, "PAYMOB_TIMEOUT_SECONDS", 10)

        def send():
            resp = httpx.request(method, f"{self.base}{path}", timeout=timeout, **kwargs)
            if resp.status_code >= 400:
                raise PaymobError(f"Paymob answered {resp.status_code}")
            try:
                return resp.json()
            except ValueError:
                raise PaymobError("Paymob returned a body that is not JSON") from None

        try:
            return CircuitBreaker("paymob").call(send)
        except httpx.HTTPError as exc:
            raise PaymobError(f"Paymob request failed: {type(exc).__name__}") from exc

    def _auth(self) -> dict:
        return {"Authorization": f"Token {self._secret_key()}"}

    # ── intention ──
    def create_intention(self, intent: PaymentIntent, billing: dict | None = None) -> dict:
        billing = billing or {}
        enabled = [c.upper() for c in getattr(settings, "PAYMOB_CURRENCIES", ["EGP"])]
        if (intent.currency or "").upper() not in enabled:
            raise PaymobCurrencyNotEnabled(
                f"Paymob is not enabled for {intent.currency}; enabled: {', '.join(enabled)}."
            )
        phone = (billing.get("phone_number") or "").strip()
        if not phone:
            raise PaymobBillingDataMissing("A mobile number is required to pay.")
        amount = minor_units(intent.amount)
        first = billing.get("first_name") or "NA"
        last = billing.get("last_name") or "NA"
        email = billing.get("email") or "na@example.invalid"
        body = {
            "amount": amount,
            "currency": intent.currency,
            "payment_methods": [self.integration_id(intent.method or "card")],
            "items": [
                {
                    "name": f"USAM {intent.reference}",
                    "amount": amount,
                    "description": "USAM payment",
                    "quantity": 1,
                }
            ],
            "billing_data": {
                "first_name": first,
                "last_name": last,
                "email": email,
                "phone_number": phone,
                "apartment": "NA",
                "floor": "NA",
                "street": "NA",
                "building": "NA",
                "shipping_method": "NA",
                "postal_code": "NA",
                "city": "NA",
                "country": "EGY",
                "state": "NA",
            },
            "customer": {"first_name": first, "last_name": last, "email": email},
            "special_reference": str(intent.uuid),
        }
        if getattr(settings, "PAYMENT_NOTIFICATION_URL", ""):
            body["notification_url"] = settings.PAYMENT_NOTIFICATION_URL
        if getattr(settings, "PAYMENT_RETURN_URL", ""):
            body["redirection_url"] = settings.PAYMENT_RETURN_URL
        return self._request("POST", "/v1/intention/", json=body, headers=self._auth())

    def checkout_url(self, client_secret: str) -> str:
        public = getattr(settings, "PAYMOB_PUBLIC_KEY", "") or ""
        query = urlencode({"publicKey": public, "clientSecret": client_secret})
        return f"{self.base}/unifiedcheckout/?{query}"

    def charge(self, intent: PaymentIntent, billing: dict | None = None) -> PaymentIntent:
        """Create the intention. The buyer pays on Paymob's page; the intent stays PROCESSING."""
        data = self.create_intention(intent, billing)
        secret = data.get("client_secret")
        if not secret:
            raise PaymobError("Paymob did not return a client_secret")
        intent.gateway = self.name
        intent.gateway_ref = str(data.get("id", ""))[:120]
        intent.provider_data = {**intent.provider_data, "client_secret": secret}
        intent.save(update_fields=["gateway", "gateway_ref", "provider_data", "updated_at"])
        return intent

    def checkout_info(self, intent: PaymentIntent) -> dict | None:
        secret = (intent.provider_data or {}).get("client_secret")
        if intent.gateway != self.name or not secret:
            return None
        return {
            "provider": self.name,
            "url": self.checkout_url(secret),
            "clientSecret": secret,
            "publicKey": getattr(settings, "PAYMOB_PUBLIC_KEY", "") or "",
        }

    # ── callbacks ──
    def verify_callback(self, obj: dict, received_hmac: str) -> bool:
        return verify_hmac(obj, received_hmac, self.hmac_secret)

    # ── refund / void / inquire ──
    def _txn_id(self, intent: PaymentIntent) -> int:
        txn = (intent.provider_data or {}).get("transaction_id")
        if not txn:
            raise PaymobError("No Paymob transaction id is recorded for this payment.")
        return int(txn)

    def refund(
        self, intent: PaymentIntent, amount: Decimal, attempt_id: str | None = None
    ) -> PaymentIntent:
        """Ask Paymob to refund. The caller posts the ledger entry and moves the state.
        shortcut: Paymob's refund endpoint takes no idempotency key, so `attempt_id` is accepted
        and not sent. Upgrade if Paymob adds one."""
        self._request(
            "POST",
            "/api/acceptance/void_refund/refund",
            json={"transaction_id": self._txn_id(intent), "amount_cents": minor_units(amount)},
            headers=self._auth(),
        )
        return intent

    def void(self, intent: PaymentIntent) -> PaymentIntent:
        self._request(
            "POST",
            "/api/acceptance/void_refund/void",
            json={"transaction_id": self._txn_id(intent)},
            headers=self._auth(),
        )
        return intent

    def inquire(self, intent: PaymentIntent) -> dict:
        """Read a transaction. Returns the provider's transaction object."""
        api_key = getattr(settings, "PAYMOB_API_KEY", "") or ""
        if not api_key:
            raise PaymobNotConfigured("PAYMOB_API_KEY is not set.")
        token = self._request("POST", "/api/auth/tokens", json={"api_key": api_key}).get("token")
        if not token:
            raise PaymobError("Paymob did not return an auth token")
        return self._request(
            "GET", f"/api/acceptance/transactions/{self._txn_id(intent)}", params={"token": token}
        )
