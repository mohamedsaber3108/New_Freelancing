"""
FX records for payments taken in a currency other than the base one (spec 06 req 1.4).

EGP is the base currency. When a payment in another currency (USD, where the provider allows it)
succeeds, `record_for_intent` writes an `FXQuote` and a `Conversion` that keep both amounts and
the rate used, so reporting can show EGP without changing what the client paid. The rate comes
from the latest stored `ExchangeRate` row. No live feed is assumed. With no stored rate nothing is
written and the gap is logged: a rate is never invented.
"""

from __future__ import annotations

import logging
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from .models import Conversion, ExchangeRate, FXQuote, PaymentIntent

logger = logging.getLogger(__name__)

BASE_CURRENCY = "EGP"
CENT = Decimal("0.01")


def record_for_intent(intent: PaymentIntent) -> Conversion | None:
    """Record the conversion for a succeeded payment. Safe to call twice."""
    currency = (intent.currency or "").upper()
    if not currency or currency == BASE_CURRENCY:
        return None
    existing = FXQuote.objects.filter(
        provider_reference=intent.reference, source_currency=currency
    ).first()
    if existing is not None:
        return existing.conversions.first()
    rate_row = (
        ExchangeRate.objects.filter(base_currency_code=currency, quote_currency_code=BASE_CURRENCY)
        .order_by("-as_of", "-created_at")
        .first()
    )
    if rate_row is None:
        logger.warning("no %s->%s rate stored for payment %s", currency, BASE_CURRENCY, intent.pk)
        return None
    converted = (intent.amount * rate_row.rate).quantize(CENT, ROUND_HALF_UP)
    quote = FXQuote.objects.create(
        source_currency=currency,
        destination_currency=BASE_CURRENCY,
        rate=rate_row.rate,
        provider=rate_row.provider,
        provider_reference=intent.reference,
        expires_at=timezone.now(),
    )
    return Conversion.objects.create(
        quote=quote,
        source_amount=intent.amount,
        source_currency=currency,
        destination_amount=converted,
        destination_currency=BASE_CURRENCY,
        rate=rate_row.rate,
        base_reporting_amount=converted,
    )
