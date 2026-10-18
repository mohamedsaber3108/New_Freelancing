"""Phase 13 — per-domain account-deletion consumers: execution, idempotency, retention, blocking."""

from __future__ import annotations

import pytest

from apps.legal import enforcement
from apps.legal.deletion_consumers import execute_domain, has_open_obligations
from apps.legal.deletion_matrix import DELETION_MATRIX, RETAINED_DOMAINS
from apps.legal.models import (
    AccountDeletionRequest,
    DeletionDomainExecution,
    LegalHold,
    MarketingPreference,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user(
        email="del@example.com", password="x", first_name="Del", last_name="User"
    )


def test_retained_domains_are_never_deleted():
    for domain in RETAINED_DOMAINS:
        result = execute_domain(object(), domain, "RETAIN_RESTRICTED")
        assert result.status == "done"
        assert "retained" in result.detail


def test_marketing_prefs_consumer_deletes(user):
    MarketingPreference.objects.create(user=user, email=True)
    result = execute_domain(user, "marketing_preferences", "DELETE")
    assert result.status == "done"
    assert MarketingPreference.objects.filter(user=user).count() == 0


def test_identity_consumer_anonymizes_in_place(user):
    result = execute_domain(user, "identity", "ANONYMIZE")
    assert result.status == "done"
    user.refresh_from_db()
    assert user.first_name == "" and user.last_name == ""


def test_unknown_domain_degrades_to_skip(user):
    result = execute_domain(user, "totally_unknown_domain", "DELETE")
    assert result.status == "skipped"


def test_orchestration_records_per_domain_executions(user):
    req = AccountDeletionRequest.objects.create(user=user)
    enforcement.orchestrate_account_deletion(req)
    req.refresh_from_db()
    assert req.status == "completed"
    # One execution row per matrix domain.
    assert DeletionDomainExecution.objects.filter(request=req).count() == len(DELETION_MATRIX)
    # Retained finance domains are preserved (done+retained), never deleted.
    ledger = DeletionDomainExecution.objects.get(request=req, domain="ledger")
    assert ledger.status == "done" and "retained" in ledger.detail


def test_orchestration_is_idempotent(user):
    req = AccountDeletionRequest.objects.create(user=user)
    enforcement.orchestrate_account_deletion(req)
    first = {
        e.domain: (e.status, e.affected_count)
        for e in DeletionDomainExecution.objects.filter(request=req)
    }
    # Re-run must not duplicate rows or re-run already-done domains.
    enforcement.orchestrate_account_deletion(req)
    rows = DeletionDomainExecution.objects.filter(request=req)
    assert rows.count() == len(first)


def test_legal_hold_blocks_deletion(user):
    LegalHold.objects.create(
        scope_type="user", scope_id=str(user.uuid), status="active", reason="litigation"
    )
    req = AccountDeletionRequest.objects.create(user=user)
    enforcement.orchestrate_account_deletion(req)
    req.refresh_from_db()
    assert req.status == "blocked_by_hold"
    # Nothing executed while held.
    assert DeletionDomainExecution.objects.filter(request=req).count() == 0


def test_dry_run_makes_no_changes(user):
    MarketingPreference.objects.create(user=user, email=True)
    req = AccountDeletionRequest.objects.create(user=user)
    enforcement.orchestrate_account_deletion(req, dry_run=True)
    # No executions, prefs intact, request not completed.
    assert DeletionDomainExecution.objects.filter(request=req).count() == 0
    assert MarketingPreference.objects.filter(user=user).exists()
    req.refresh_from_db()
    assert req.status != "completed"


def test_has_open_obligations_returns_list(user):
    # With no engagement/finance rows for this user, nothing should block.
    assert has_open_obligations(user) == []
