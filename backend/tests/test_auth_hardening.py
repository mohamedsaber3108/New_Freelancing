"""T5 auth hardening: lockout per entrance, step-up on refund execution, scoped throttles."""

from decimal import Decimal

import pytest
from django.conf import settings
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import step_up
from apps.accounts.models import LoginEvent, Role
from apps.core.audit import AuditLog
from apps.core.policy import Decision, PolicyRequest, authorize
from apps.finance.models import RefundCase
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

PW = "testpass12345"


def _login(client, email, password):
    return client.post("/api/v1/auth/login", {"email": email, "password": password}, format="json")


def _bearer(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


# ── Lockout: JWT API entrance ────────────────────────────────────────────────
@pytest.mark.security
def test_sixth_wrong_login_is_locked_even_with_right_password_and_alerts(api_client, user):
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        assert _login(api_client, user.email, "wrong-password").status_code == 400
    locked = _login(api_client, user.email, PW)  # correct password, still refused
    assert locked.status_code == 429
    assert LoginEvent.objects.filter(email=user.email, result="blocked").count() == 1
    # Alert: exactly one audit row, written when the threshold was reached.
    assert AuditLog.objects.filter(action="auth.login.locked").count() == 1


@pytest.mark.security
def test_four_failures_then_success_is_not_locked_and_resets_counter(api_client, user):
    for _ in range(settings.AUTH_LOCKOUT_FAILURES - 1):
        _login(api_client, user.email, "wrong-password")
    assert _login(api_client, user.email, PW).status_code == 200
    for _ in range(settings.AUTH_LOCKOUT_FAILURES - 1):
        _login(api_client, user.email, "wrong-password")
    assert _login(api_client, user.email, PW).status_code == 200


@pytest.mark.security
def test_lockout_is_per_email_and_normal_users_unaffected(api_client, user):
    other = UserFactory()
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        _login(api_client, user.email, "wrong-password")
    assert _login(api_client, other.email, PW).status_code == 200


# ── Lockout: Django admin entrance ───────────────────────────────────────────
@pytest.mark.security
def test_admin_login_locks_after_failures_and_refuses_correct_password(client):
    staff = UserFactory(role=Role.PLATFORM_ADMIN, is_staff=True, is_superuser=True)
    url = "/" + settings.ADMIN_URL
    login = url + "login/"
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        client.post(login, {"username": staff.email, "password": "wrong-password"})
    client.post(login, {"username": staff.email, "password": PW})
    assert "_auth_user_id" not in client.session  # correct password, still not signed in
    assert LoginEvent.objects.filter(email=staff.email, result="blocked").exists()
    assert AuditLog.objects.filter(action="auth.login.locked").count() == 1


def test_admin_login_still_works_for_unlocked_staff(client):
    staff = UserFactory(role=Role.PLATFORM_ADMIN, is_staff=True, is_superuser=True)
    client.post("/" + settings.ADMIN_URL + "login/", {"username": staff.email, "password": PW})
    assert client.session["_auth_user_id"] == str(staff.pk)


# ── Step-up ──────────────────────────────────────────────────────────────────
def _refund_ready_for_execute(requester):
    case = RefundCase.objects.create(user=requester, amount_requested=Decimal("100"))
    return case


def _approved_case(admin, requester):
    case = _refund_ready_for_execute(requester)
    res = _bearer(admin).post(
        f"/api/v1/refunds/{case.uuid}/approve", {"engagementState": "before_work"}, format="json"
    )
    assert res.status_code == 200
    return case


@pytest.mark.security
def test_refund_execute_without_step_up_is_403_with_code_and_with_it_passes(user):
    admin = UserFactory(role=Role.PLATFORM_ADMIN, is_staff=True)
    case = _approved_case(admin, user)
    client = _bearer(admin)
    url = f"/api/v1/refunds/{case.uuid}/execute"

    denied = client.post(url, {}, format="json")
    assert denied.status_code == 403
    assert "confirm your password" in denied.json()["message"]
    assert denied.json()["code"] == "STEP_UP_REQUIRED"  # the UI keys its re-auth prompt on this

    proof = client.post("/api/v1/auth/step-up", {"password": PW}, format="json")
    assert proof.status_code == 200
    token = proof.json()["data"]["stepUpToken"]
    # Spec 12: step-up alone no longer moves money. It opens a request for a second approver.
    ok = client.post(url, {"reason": "customer asked"}, format="json", HTTP_X_STEP_UP_TOKEN=token)
    assert ok.status_code == 202
    assert ok.json()["data"]["approval"] == "pending"
    case.refresh_from_db()
    assert case.status == "approved"


@pytest.mark.security
def test_step_up_wrong_password_rejected_and_counts_toward_lockout(user):
    client = _bearer(user)
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        assert (
            client.post("/api/v1/auth/step-up", {"password": "no"}, format="json").status_code
            == 400
        )
    assert client.post("/api/v1/auth/step-up", {"password": PW}, format="json").status_code == 429


@pytest.mark.security
def test_step_up_proof_is_bound_to_user_and_expires(user, settings):
    other = UserFactory()
    token = step_up.issue(user)
    assert step_up.is_verified(user, token) is True
    assert step_up.is_verified(other, token) is False
    assert step_up.is_verified(user, "garbage") is False
    settings.STEP_UP_TTL_SECONDS = -1
    assert step_up.is_verified(user, token) is False


@pytest.mark.security
def test_non_finance_user_cannot_execute_even_with_step_up(user):
    case = _refund_ready_for_execute(user)
    client = _bearer(user)
    token = step_up.issue(user)
    res = client.post(
        f"/api/v1/refunds/{case.uuid}/execute", {}, format="json", HTTP_X_STEP_UP_TOKEN=token
    )
    assert res.status_code == 403


@pytest.mark.security
@pytest.mark.parametrize("action", ["payout.manage", "refund.create"])
def test_policy_engine_requires_step_up_even_for_platform_admin(action):
    admin = UserFactory(role=Role.PLATFORM_ADMIN, is_staff=True)
    assert authorize(PolicyRequest(admin, action)) is Decision.REQUIRE_STEP_UP
    ctx = {"step_up_verified": True}
    assert authorize(PolicyRequest(admin, action, context=ctx)) is Decision.ALLOW


@pytest.mark.security
def test_is_allowed_callers_use_no_step_up_action():
    # Callers of is_allowed (grep, T5 review): marketplace/views.py "service.create",
    # talent/views.py "skill.manage", PolicyPermission.required_action (no view sets it).
    # is_allowed has no step-up proof, so a step-up action there would always be denied.
    from apps.core.permissions_catalog import STEP_UP_ACTIONS

    assert not {"service.create", "skill.manage"} & STEP_UP_ACTIONS


# ── Password reset ends a lockout ────────────────────────────────────────────
@pytest.mark.security
def test_valid_password_reset_clears_lockout(api_client, user):
    from apps.accounts.tokens import AuthToken, AuthTokenPurpose

    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        _login(api_client, user.email, "wrong-password")
    assert _login(api_client, user.email, PW).status_code == 429
    _, raw = AuthToken.issue(user, AuthTokenPurpose.PASSWORD_RESET)
    new_pw = "brand-new-pass-98765"
    done = api_client.post(
        "/api/v1/auth/reset-password", {"token": raw, "password": new_pw}, format="json"
    )
    assert done.status_code == 200
    assert _login(api_client, user.email, new_pw).status_code == 200


@pytest.mark.security
def test_invalid_reset_token_does_not_clear_lockout(api_client, user):
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        _login(api_client, user.email, "wrong-password")
    bad = api_client.post(
        "/api/v1/auth/reset-password",
        {"token": "x" * 40, "password": "brand-new-pass-98765"},
        format="json",
    )
    assert bad.status_code == 400
    assert _login(api_client, user.email, PW).status_code == 429


# ── CORS: step-up header ─────────────────────────────────────────────────────
@pytest.mark.security
def test_cors_preflight_allows_step_up_header(client):
    res = client.options(
        "/api/v1/auth/step-up",
        HTTP_ORIGIN=settings.CORS_ALLOWED_ORIGINS[0],
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS="x-step-up-token,content-type,authorization",
    )
    assert "x-step-up-token" in res["Access-Control-Allow-Headers"]


# ── Proxy header trust ───────────────────────────────────────────────────────
@pytest.mark.security
def test_throttle_ident_ignores_spoofed_forwarded_for_by_default():
    from rest_framework.request import Request
    from rest_framework.test import APIRequestFactory
    from rest_framework.throttling import AnonRateThrottle

    assert settings.REST_FRAMEWORK["NUM_PROXIES"] == 0
    req = APIRequestFactory().get("/", HTTP_X_FORWARDED_FOR="6.6.6.6", REMOTE_ADDR="1.2.3.4")
    assert AnonRateThrottle().get_ident(Request(req)) == "1.2.3.4"


# ── Scoped throttles ─────────────────────────────────────────────────────────
@pytest.mark.security
def test_payment_endpoint_returns_429_after_rate_limit(auth_client, monkeypatch):
    from django.core.cache import cache

    cache.clear()
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "payment", "2/min")
    codes = [
        auth_client.post("/api/v1/engagement/checkout", {}, format="json").status_code
        for _ in range(3)
    ]
    cache.clear()
    assert codes[-1] == 429
    assert 429 not in codes[:2]
