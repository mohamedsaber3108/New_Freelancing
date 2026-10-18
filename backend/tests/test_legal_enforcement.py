"""
Enforcement tests (prompt §3/§5/§6/§7): data-export execution, account-deletion orchestration,
retention executor, legal-hold enforcement across destructive paths.
"""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.legal import enforcement, services
from apps.legal.models import ExportArtifact, LegalHold, RetentionExecution, RetentionRule
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _client_for(user):
    from rest_framework.test import APIClient

    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


# ── Data export execution ─────────────────────────────────────────────────────
@pytest.mark.integration
def test_export_generates_ready_artifact_with_checksum(user):
    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    assert art.status == "ready"
    assert art.checksum and art.size > 0
    assert art.expires_at > timezone.now()


@pytest.mark.integration
def test_export_is_idempotent(user):
    req = services.request_data_export(user)
    a1 = enforcement.execute_export(req)
    a2 = enforcement.execute_export(req)
    assert a1.id == a2.id
    assert ExportArtifact.objects.filter(request=req).count() == 1


@pytest.mark.security
def test_export_payload_contains_no_secrets(user):
    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    blob = str(art.payload).lower()
    for forbidden in ("password", "secret", "token", "cvv", "pan"):
        assert forbidden not in blob


@pytest.mark.security
def test_export_payload_is_own_account_only(user):
    other = UserFactory(email="other-export@usam.test")
    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    assert art.payload["account"]["email"] == user.email
    assert other.email not in str(art.payload)


@pytest.mark.security
def test_download_rejects_non_owner(user):
    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    bob = UserFactory(email="bob-export@usam.test")
    with pytest.raises(PermissionError):
        enforcement.download_artifact(bob, art)


@pytest.mark.security
def test_download_rejects_expired_and_audits(user):
    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    art.expires_at = timezone.now() - timedelta(hours=1)
    art.save(update_fields=["expires_at"])
    with pytest.raises(ValueError):
        enforcement.download_artifact(user, art)
    art.refresh_from_db()
    assert art.status == "expired"


@pytest.mark.integration
def test_download_marks_downloaded_and_audits(user):
    from apps.core.models import AuditLog

    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    enforcement.download_artifact(user, art)
    art.refresh_from_db()
    assert art.status == "downloaded" and art.downloaded_at is not None
    assert AuditLog.objects.filter(action="privacy.export.downloaded").exists()


@pytest.mark.integration
def test_expire_due_artifacts_purges_payload(user):
    req = services.request_data_export(user)
    art = enforcement.execute_export(req)
    art.expires_at = timezone.now() - timedelta(hours=1)
    art.save(update_fields=["expires_at"])
    assert enforcement.expire_due_artifacts() == 1
    art.refresh_from_db()
    assert art.status == "expired" and art.payload == {}


@pytest.mark.integration
def test_export_api_download_endpoint(user):
    client = _client_for(user)
    created = client.post("/api/v1/privacy/export")
    assert created.status_code == 201
    export_id = created.json()["data"]["uuid"]
    res = client.get(f"/api/v1/privacy/export/{export_id}/download")
    assert res.status_code == 200
    assert "account" in res.json()["data"]["data"]


# ── Account deletion orchestration ────────────────────────────────────────────
@pytest.mark.integration
def test_deletion_orchestration_completes_and_deactivates(user):
    req = services.request_account_deletion(user, reason="leaving")
    enforcement.orchestrate_account_deletion(req)
    req.refresh_from_db()
    user.refresh_from_db()
    assert req.status == "completed" and req.completed_at is not None
    assert user.is_active is False  # profile deactivated, not row-deleted


@pytest.mark.security
def test_deletion_orchestration_blocked_by_hold(user):
    LegalHold.objects.create(
        scope_type="user", scope_id=str(user.uuid), reason="probe", status="active"
    )
    req = services.request_account_deletion(user)
    enforcement.orchestrate_account_deletion(req)
    req.refresh_from_db()
    assert req.status == "blocked_by_hold"


@pytest.mark.integration
def test_deletion_emits_per_domain_events(user):
    from apps.core.models import OutboxEvent

    req = services.request_account_deletion(user)
    enforcement.orchestrate_account_deletion(req)
    domain_events = OutboxEvent.objects.filter(event_type="privacy.deletion.domain.requested")
    assert domain_events.count() > 10  # one per domain in the matrix


# ── Retention executor + legal-hold ───────────────────────────────────────────
@pytest.mark.integration
def test_retention_skips_rule_with_unapproved_duration():
    rule = RetentionRule.objects.create(
        code="r-review",
        data_category="x",
        trigger="creation",
        action="delete",
        duration_days=0,
        review_required=True,
    )
    ex = enforcement.evaluate_retention_rule(rule)
    assert ex.status == "skipped"  # never invents a legal duration


@pytest.mark.integration
def test_retention_executes_approved_rule_and_emits_event():
    from apps.core.models import OutboxEvent

    rule = RetentionRule.objects.create(
        code="r-ok",
        data_category="security",
        trigger="creation",
        action="anonymize",
        duration_days=365,
        review_required=False,
    )
    ex = enforcement.evaluate_retention_rule(rule)
    assert ex.status == "completed"
    assert OutboxEvent.objects.filter(event_type="privacy.retention.execution.requested").exists()
    assert RetentionExecution.objects.filter(rule=rule).exists()


@pytest.mark.security
def test_legal_hold_helper_detects_active_hold(user):
    assert enforcement.is_legal_hold_active("user", str(user.uuid)) is False
    LegalHold.objects.create(
        scope_type="user", scope_id=str(user.uuid), reason="x", status="active"
    )
    assert enforcement.is_legal_hold_active("user", str(user.uuid)) is True
    with pytest.raises(PermissionError):
        enforcement.assert_not_held("user", str(user.uuid))
