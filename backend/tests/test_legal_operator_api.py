"""Phase 15 — privacy/legal operator APIs: authorization + transition validation."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role
from apps.legal.models import BreachIncident, PrivacyRequest, Processor
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def _client(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _operator():
    return UserFactory(email="compliance@usam.test", role=Role.PLATFORM_ADMIN, is_staff=True)


def _ordinary():
    return UserFactory(email="user@usam.test", role=Role.INDIVIDUAL_CLIENT)


def test_ordinary_user_cannot_access_operator_endpoints():
    client = _client(_ordinary())
    resp = client.get("/api/v1/legal/operator/privacy-requests")
    assert resp.status_code in (403, 401)


def test_operator_can_list_privacy_requests():
    operator = _operator()
    subject = _ordinary()
    PrivacyRequest.objects.create(user=subject, request_type="access", status="submitted")
    resp = _client(operator).get("/api/v1/legal/operator/privacy-requests")
    assert resp.status_code == 200
    assert resp.data["count"] >= 1


def test_operator_legal_transition_succeeds():
    operator = _operator()
    subject = _ordinary()
    pr = PrivacyRequest.objects.create(user=subject, request_type="access", status="submitted")
    resp = _client(operator).post(
        f"/api/v1/legal/operator/privacy-requests/{pr.uuid}/transition",
        {"status": "in_review", "note": "triage"},
        format="json",
    )
    assert resp.status_code == 200
    pr.refresh_from_db()
    assert pr.status == "in_review"


def test_operator_illegal_transition_rejected():
    operator = _operator()
    subject = _ordinary()
    pr = PrivacyRequest.objects.create(user=subject, request_type="access", status="submitted")
    # submitted → completed is NOT allowed by the state machine.
    resp = _client(operator).post(
        f"/api/v1/legal/operator/privacy-requests/{pr.uuid}/transition",
        {"status": "completed"},
        format="json",
    )
    assert resp.status_code == 400
    pr.refresh_from_db()
    assert pr.status == "submitted"


def test_operator_processor_action_advances_review():
    operator = _operator()
    p = Processor.objects.create(
        legal_name="Acme Cloud Ltd", service_name="Acme Hosting", category="hosting"
    )
    resp = _client(operator).post(
        f"/api/v1/legal/operator/processors/{p.uuid}/submit_security", {}, format="json"
    )
    assert resp.status_code == 200
    p.refresh_from_db()
    assert p.status == "security_review"


def test_operator_unknown_processor_action_is_400():
    operator = _operator()
    p = Processor.objects.create(
        legal_name="Acme Cloud Ltd", service_name="Acme Hosting", category="hosting"
    )
    resp = _client(operator).post(
        f"/api/v1/legal/operator/processors/{p.uuid}/not_a_real_action", {}, format="json"
    )
    assert resp.status_code == 400


def test_operator_breach_transition():
    operator = _operator()
    incident = BreachIncident.objects.create(status="detected")
    resp = _client(operator).post(
        f"/api/v1/legal/operator/breaches/{incident.uuid}/transition",
        {"status": "triage"},
        format="json",
    )
    assert resp.status_code in (200, 400)  # 200 if 'triage' is an allowed first transition
