"""Unit tests for M0 foundations: Money, events idempotency, policy engine, user model."""

from decimal import Decimal

import pytest

from apps.core.money import Money
from apps.core.policy import Decision, PolicyRequest, authorize

pytestmark = pytest.mark.unit


def test_money_is_decimal_and_never_float_internally():
    m = Money(10, "usd")
    assert isinstance(m.amount, Decimal)
    assert m.currency == "USD"
    assert m.to_representation() == {"amount": 10.0, "currency": "USD"}


def test_money_add_requires_same_currency():
    with pytest.raises(ValueError):
        Money(Decimal("1"), "USD").add(Money(Decimal("1"), "EGP"))


def test_money_arithmetic_exact():
    total = Money(Decimal("0.10"), "USD").add(Money(Decimal("0.20"), "USD"))
    assert total.quantized().amount == Decimal("0.30")


def test_policy_denies_anonymous_writes():
    class Anon:
        is_authenticated = False
        is_superuser = False

    decision = authorize(PolicyRequest(actor=Anon(), action="finance.release"))
    assert decision is Decision.DENY


def test_policy_allows_superuser():
    class Super:
        is_authenticated = True
        is_superuser = True

    decision = authorize(PolicyRequest(actor=Super(), action="finance.release"))
    assert decision is Decision.ALLOW


@pytest.mark.django_db
def test_event_consumer_idempotency():
    import uuid

    from apps.core.events import already_processed, mark_processed

    eid = uuid.uuid4()
    assert already_processed(eid, "test-consumer") is False
    assert mark_processed(eid, "test-consumer") is True
    # Second time is a duplicate — must not "process" again.
    assert mark_processed(eid, "test-consumer") is False
    assert already_processed(eid, "test-consumer") is True


@pytest.mark.django_db
def test_outbox_emit_writes_pending_event():
    from apps.core.events import emit
    from apps.core.models import OutboxEvent

    ev = emit("identity.user.created", "user", "abc-123", {"email": "x@y.z"})
    assert ev.status == OutboxEvent.STATUS_PENDING
    assert OutboxEvent.objects.filter(event_type="identity.user.created").count() == 1


@pytest.mark.django_db
def test_user_soft_delete_and_permissions():
    from apps.accounts.models import Role, User

    u = User.objects.create_user(email="s@usam.test", password="pw12345678", role=Role.FREELANCER)
    assert "project.manage" in u.permissions_list
    u.soft_delete()
    assert u.is_deleted and u.deleted_at and not u.is_active


@pytest.mark.django_db
def test_staff_section_permissions_only_for_staff():
    """The SPA admin menu (FRL-ADM-02) reads these; only is_staff users get them."""
    from apps.accounts.models import Role, User

    admin = User.objects.create_user(
        email="a@usam.test", password="pw12345678", role=Role.PLATFORM_ADMIN, is_staff=True
    )
    for name in ("admin.access", "support.manage", "dispute.manage", "audit.read"):
        assert name in admin.permissions_list

    not_staff = User.objects.create_user(
        email="b@usam.test", password="pw12345678", role=Role.PLATFORM_ADMIN, is_staff=False
    )
    assert "admin.access" not in not_staff.permissions_list
    assert "support.manage" not in not_staff.permissions_list
    assert "audit.read" not in not_staff.permissions_list

    freelancer = User.objects.create_user(
        email="c@usam.test", password="pw12345678", role=Role.FREELANCER, is_staff=True
    )
    assert "dispute.manage" not in freelancer.permissions_list
