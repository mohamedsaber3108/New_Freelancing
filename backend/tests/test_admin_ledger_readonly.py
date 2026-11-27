"""A-00 / T3: ledger and payment records are read-only in Django admin, and finance and
legal operator APIs refuse users without the right platform role (including staff users)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.contrib import admin
from django.test import Client, RequestFactory
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role
from apps.finance import ledger
from apps.finance.models import (
    Chargeback,
    LedgerAccount,
    LedgerEntry,
    LedgerTransaction,
    Order,
    PaymentIntent,
    PaymentWebhookEvent,
    Payout,
    Refund,
    RefundCase,
    Wallet,
)
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

LOCKED_MODELS = [
    LedgerAccount,
    LedgerTransaction,
    Order,
    PaymentIntent,
    Payout,
    PaymentWebhookEvent,
    Wallet,
    Refund,
    RefundCase,
    Chargeback,
]


def _superuser():
    return UserFactory(email="root@usam.test", is_staff=True, is_superuser=True)


def _api(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


@pytest.mark.security
@pytest.mark.parametrize("model", LOCKED_MODELS, ids=lambda m: m.__name__)
def test_money_models_refuse_add_change_delete_even_for_superuser(model):
    request = RequestFactory().get("/")
    request.user = _superuser()
    model_admin = admin.site._registry[model]
    assert model_admin.has_add_permission(request) is False
    assert model_admin.has_change_permission(request) is False
    assert model_admin.has_delete_permission(request) is False


@pytest.mark.security
@pytest.mark.parametrize("model", LOCKED_MODELS, ids=lambda m: m.__name__)
def test_money_models_keep_view_permission_for_superuser(model):
    request = RequestFactory().get("/")
    request.user = _superuser()
    assert admin.site._registry[model].has_view_permission(request) is True


@pytest.mark.security
def test_ledger_entry_inline_is_read_only():
    request = RequestFactory().get("/")
    request.user = _superuser()
    inlines = [i for i in admin.site._registry[LedgerTransaction].inlines if i.model is LedgerEntry]
    assert len(inlines) == 1
    inline = inlines[0](LedgerTransaction, admin.site)
    assert inline.has_add_permission(request, None) is False
    assert inline.has_change_permission(request, None) is False
    assert inline.has_delete_permission(request, None) is False


@pytest.mark.security
def test_admin_http_blocks_edit_and_delete_of_ledger_rows(user, settings):
    # The test run has no collected static manifest; plain storage lets admin pages render.
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    txn = ledger.fund_escrow("ref-t3", payer_user=user, amount=Decimal("50.00"))
    account = LedgerAccount.objects.filter(code="escrow").first()
    entry_count = LedgerEntry.objects.filter(transaction=txn).count()
    client = Client()
    client.force_login(_superuser())

    # Page for a ledger row is read-only: change form shows no save controls.
    page = client.get(reverse("admin:finance_ledgertransaction_change", args=[txn.pk]))
    assert page.status_code == 200
    assert b'name="_save"' not in page.content

    # Add, change and delete are refused with 403 and nothing changes.
    assert client.get(reverse("admin:finance_ledgeraccount_add")).status_code == 403
    changed = client.post(
        reverse("admin:finance_ledgeraccount_change", args=[account.pk]), {"code": "hacked"}
    )
    assert changed.status_code == 403
    deleted = client.post(
        reverse("admin:finance_ledgertransaction_delete", args=[txn.pk]), {"post": "yes"}
    )
    assert deleted.status_code == 403
    account.refresh_from_db()
    assert account.code == "escrow"
    assert LedgerTransaction.objects.filter(pk=txn.pk).exists()
    assert LedgerEntry.objects.filter(transaction=txn).count() == entry_count


@pytest.mark.security
def test_staff_without_finance_role_is_refused_everywhere(user):
    # is_staff alone is not a key: role is an ordinary client.
    staff = UserFactory(email="staff@usam.test", is_staff=True, role=Role.INDIVIDUAL_CLIENT)

    # Django admin: staff with no model permissions gets 403 on the ledger pages.
    client = Client()
    client.force_login(staff)
    assert client.get(reverse("admin:finance_ledgertransaction_changelist")).status_code == 403
    assert client.get(reverse("admin:finance_order_changelist")).status_code == 403

    # Finance governance APIs.
    api = _api(staff)
    assert api.get("/api/v1/chargebacks").status_code == 403
    assert api.post("/api/v1/refunds/x/approve", {}, format="json").status_code == 403
    assert api.post("/api/v1/refunds/x/reject", {}, format="json").status_code == 403
    assert api.post("/api/v1/refunds/x/execute", {}, format="json").status_code == 403

    # Legal operator API.
    assert api.get("/api/v1/legal/operator/privacy-requests").status_code == 403


@pytest.mark.security
def test_anonymous_cannot_reach_admin_or_finance_apis():
    assert Client().get(reverse("admin:finance_ledgeraccount_changelist")).status_code == 302
    assert APIClient().get("/api/v1/chargebacks").status_code in (401, 403)
