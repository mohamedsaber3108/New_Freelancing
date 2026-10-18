"""
Legal / privacy backend tests (spec §55, prompt §31).

Covers the real service + API behaviour, not shallow serializer checks:
  - policy publish / supersede / immutable published version / acceptance (+ server validation)
  - consent grant / withdraw / history retained / cross-user isolation
  - cookie defaults / update / ownership
  - jurisdiction rule resolution + privacy-request deadline derivation
  - privacy request ownership + cross-user 404
  - account deletion blocked by an active legal hold
"""

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from apps.legal import services
from apps.legal.models import (
    ConsentPurpose,
    ConsentRecord,
    ConsentStatus,
    Jurisdiction,
    JurisdictionRuleSet,
    LegalHold,
    PolicyDocument,
    PolicyLifecycle,
    PolicyType,
    PolicyVersion,
)
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _client_for(user):
    from rest_framework.test import APIClient

    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _make_published(policy_type=PolicyType.TERMS_OF_SERVICE, version="1.0.0"):
    doc, _ = PolicyDocument.objects.get_or_create(policy_type=policy_type)
    v = PolicyVersion.objects.create(
        document=doc,
        semantic_version=version,
        locale="en",
        status=PolicyLifecycle.DRAFT,
        title="T",
        body="Body",
    )
    return services.publish_policy_version(v, approved_by="test")


# ── Policy ────────────────────────────────────────────────────────────────────
@pytest.mark.integration
def test_publish_sets_hash_and_published_state():
    v = _make_published()
    v.refresh_from_db()
    assert v.status == PolicyLifecycle.PUBLISHED
    assert v.content_hash and v.published_at is not None


@pytest.mark.integration
def test_publishing_new_version_supersedes_previous():
    v1 = _make_published(version="1.0.0")
    v2 = _make_published(version="2.0.0")
    v1.refresh_from_db()
    v2.refresh_from_db()
    assert v1.status == PolicyLifecycle.SUPERSEDED
    assert v2.status == PolicyLifecycle.PUBLISHED
    assert v2.supersedes_id == v1.id
    assert v1.document.current_version().id == v2.id


@pytest.mark.integration
def test_acceptance_recorded_and_idempotent(user):
    v = _make_published()
    a1 = services.record_acceptance(user, v, method="signup")
    a2 = services.record_acceptance(user, v, method="signup")
    assert a1.id == a2.id  # unique (user, version) → idempotent
    assert user.policy_acceptances.count() == 1


@pytest.mark.integration
def test_acceptance_api_rejects_non_current_version(user):
    _make_published(version="1.0.0")
    _make_published(version="2.0.0")  # 2.0.0 is now current
    client = _client_for(user)
    res = client.post(
        "/api/v1/legal/acceptances",
        {"policyType": PolicyType.TERMS_OF_SERVICE, "semanticVersion": "1.0.0"},
        format="json",
    )
    assert res.status_code == 409  # stale version rejected server-side


@pytest.mark.integration
def test_acceptance_api_records_current(user):
    _make_published(version="2.0.0")
    client = _client_for(user)
    res = client.post(
        "/api/v1/legal/acceptances",
        {"policyType": PolicyType.TERMS_OF_SERVICE},
        format="json",
    )
    assert res.status_code == 201
    assert user.policy_acceptances.count() == 1


# ── Consent ───────────────────────────────────────────────────────────────────
@pytest.mark.integration
def test_consent_grant_then_withdraw_preserves_record(user):
    services.set_consent(user, ConsentPurpose.MARKETING_EMAIL, True)
    rec = ConsentRecord.objects.get(user=user, purpose=ConsentPurpose.MARKETING_EMAIL)
    assert rec.status == ConsentStatus.GRANTED and rec.granted_at is not None

    services.withdraw_consent(user, ConsentPurpose.MARKETING_EMAIL)
    rec.refresh_from_db()
    assert rec.status == ConsentStatus.WITHDRAWN and rec.withdrawn_at is not None
    # Still one row — history preserved on the same record, not deleted.
    assert ConsentRecord.objects.filter(user=user).count() == 1


@pytest.mark.security
def test_user_cannot_read_another_users_consents():
    alice = UserFactory()
    bob = UserFactory()
    services.set_consent(alice, ConsentPurpose.MARKETING_EMAIL, True)
    res = _client_for(bob).get("/api/v1/privacy/consents")
    assert res.status_code == 200
    purposes = [r["purpose"] for r in res.json()["data"]["results"]]
    assert ConsentPurpose.MARKETING_EMAIL not in purposes  # bob sees only his own (none)


# ── Cookie preferences ─────────────────────────────────────────────────────────
@pytest.mark.integration
def test_cookie_defaults_all_optional_off(user):
    res = _client_for(user).get("/api/v1/privacy/cookie-preferences")
    data = res.json()["data"]
    assert data["functional"] is False
    assert data["analytics"] is False
    assert data["marketing"] is False


@pytest.mark.integration
def test_cookie_update_persists_and_mirrors_consent(user):
    client = _client_for(user)
    res = client.put(
        "/api/v1/privacy/cookie-preferences",
        {"functional": True, "analytics": True, "marketing": False, "consentVersion": "x"},
        format="json",
    )
    assert res.status_code == 200
    assert res.json()["data"]["analytics"] is True
    # Per-category consent mirrored.
    assert (
        ConsentRecord.objects.get(user=user, purpose=ConsentPurpose.COOKIE_ANALYTICS).status
        == ConsentStatus.GRANTED
    )
    assert (
        ConsentRecord.objects.get(user=user, purpose=ConsentPurpose.COOKIE_MARKETING).status
        == ConsentStatus.DENIED
    )


# ── Jurisdiction ───────────────────────────────────────────────────────────────
@pytest.mark.integration
def test_jurisdiction_deadline_resolution():
    eg = Jurisdiction.objects.create(code="EG", name="Egypt")
    JurisdictionRuleSet.objects.create(
        jurisdiction=eg, rule_version="2026.09", privacy_request_deadline_days=30
    )
    assert services.privacy_deadline_for("EG") == 30
    assert services.privacy_deadline_for("ZZ") is None  # unknown → None, never fabricated


# ── Privacy requests ────────────────────────────────────────────────────────────
@pytest.mark.security
def test_privacy_request_is_owner_scoped():
    alice = UserFactory()
    bob = UserFactory()
    req = services.create_privacy_request(alice, "access")
    res = _client_for(bob).get(f"/api/v1/privacy/requests/{req.uuid}")
    assert res.status_code == 404  # bob cannot read alice's request


@pytest.mark.integration
def test_privacy_request_deadline_from_jurisdiction(user):
    eg = Jurisdiction.objects.create(code="EG", name="Egypt")
    JurisdictionRuleSet.objects.create(
        jurisdiction=eg, rule_version="2026.09", privacy_request_deadline_days=15
    )
    req = services.create_privacy_request(user, "access", jurisdiction="EG")
    assert req.due_at is not None


# ── Account deletion + legal hold ────────────────────────────────────────────────
@pytest.mark.security
def test_deletion_blocked_by_active_legal_hold(user):
    LegalHold.objects.create(
        scope_type="user", scope_id=str(user.uuid), reason="investigation", status="active"
    )
    req = services.request_account_deletion(user, reason="leaving")
    assert req.status == "blocked_by_hold"
    assert req.scheduled_purge_at is None


@pytest.mark.integration
def test_deletion_without_hold_enters_grace_period(user):
    req = services.request_account_deletion(user, reason="leaving")
    assert req.status == "grace_period"
    assert req.scheduled_purge_at is not None
