"""Phase 16 — payout destination-change safety flow: cooldown, confirm, cancel, guard."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.finance import payout_safety
from apps.finance.models import PayoutDestination, PayoutDestinationChange
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return UserFactory(email="payee@usam.test")


def _dest(user, mask="•••• 1234", active=False):
    return PayoutDestination.objects.create(
        user=user, kind="bank", provider_token="tok_123", display_mask=mask, is_active=active
    )


def test_destination_never_stores_raw_credentials(user):
    dest = _dest(user)
    # Only a provider token + mask — no account number / IBAN field exists on the model.
    field_names = {f.name for f in PayoutDestination._meta.fields}
    assert "iban" not in field_names and "account_number" not in field_names
    assert dest.provider_token and dest.display_mask


def test_request_opens_cooldown_and_does_not_activate(user, settings):
    settings.PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS = 24
    new = _dest(user)
    change = payout_safety.request_destination_change(user, new, requested_ip="1.2.3.4")
    assert change.status == "cooldown"
    assert change.cooldown_until > timezone.now()
    assert change.notification_sent is True
    new.refresh_from_db()
    assert new.is_active is False  # NOT applied yet


def test_cannot_confirm_during_cooldown(user, settings):
    settings.PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS = 24
    new = _dest(user)
    change = payout_safety.request_destination_change(user, new)
    with pytest.raises(ValueError):
        payout_safety.confirm_destination_change(change)


def test_confirm_after_cooldown_activates_and_deactivates_previous(user, settings):
    settings.PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS = 24
    old = _dest(user, mask="•••• 0000", active=True)
    new = _dest(user, mask="•••• 1234")
    change = payout_safety.request_destination_change(user, new)
    # Simulate cooldown elapsed.
    change.cooldown_until = timezone.now() - timedelta(minutes=1)
    change.save(update_fields=["cooldown_until"])

    payout_safety.confirm_destination_change(change)
    old.refresh_from_db()
    new.refresh_from_db()
    change.refresh_from_db()
    assert new.is_active is True
    assert old.is_active is False
    assert change.status == "confirmed" and change.confirmed_at is not None


def test_payouts_blocked_during_cooldown_then_allowed(user, settings):
    settings.PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS = 24
    new = _dest(user)
    change = payout_safety.request_destination_change(user, new)
    assert payout_safety.payouts_allowed(user) is False  # blocked while in cooldown

    change.cooldown_until = timezone.now() - timedelta(minutes=1)
    change.save(update_fields=["cooldown_until"])
    assert payout_safety.payouts_allowed(user) is True


def test_cancel_change(user):
    new = _dest(user)
    change = payout_safety.request_destination_change(user, new)
    payout_safety.cancel_destination_change(change, reason="user cancelled")
    change.refresh_from_db()
    assert change.status == "cancelled"


def test_cannot_request_change_for_another_users_destination(user):
    other = UserFactory(email="other@usam.test")
    other_dest = _dest(other)
    with pytest.raises(PermissionError):
        payout_safety.request_destination_change(user, other_dest)
