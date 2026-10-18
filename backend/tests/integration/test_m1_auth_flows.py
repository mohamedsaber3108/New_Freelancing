"""M1: email verification, password reset, security center, account, verification, onboarding."""

import pytest

pytestmark = pytest.mark.integration


def _register(api_client, email="m1@usam.test"):
    return api_client.post(
        "/api/v1/auth/register",
        {
            "intent": "freelance",
            "firstName": "M",
            "lastName": "One",
            "email": email,
            "password": "strongpass123",
            "country": "EG",
            "language": "en",
            "acceptTerms": True,
        },
        format="json",
    ).json()["data"]


def test_email_verification_flow(api_client, db):
    from apps.accounts.models import User
    from apps.accounts.tokens import AuthToken, AuthTokenPurpose

    session = _register(api_client, "verify@usam.test")
    assert session["emailVerified"] is False
    user = User.objects.get(email="verify@usam.test")
    _, raw = AuthToken.issue(user, AuthTokenPurpose.EMAIL_VERIFICATION)
    resp = api_client.post("/api/v1/auth/verify-email", {"token": raw}, format="json")
    assert resp.status_code == 200
    assert resp.json()["data"]["state"] == "verified"
    user.refresh_from_db()
    assert user.email_verified is True


def test_verify_email_bad_token(api_client, db):
    resp = api_client.post("/api/v1/auth/verify-email", {"token": "nope"}, format="json")
    assert resp.status_code == 200
    assert resp.json()["data"]["state"] == "failed"


def test_forgot_password_no_enumeration(api_client, db):
    # Unknown email still returns 200 with the email echoed (no account disclosure).
    resp = api_client.post(
        "/api/v1/auth/forgot-password", {"email": "ghost@usam.test"}, format="json"
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["email"] == "ghost@usam.test"


def test_password_reset_flow(api_client, db):
    from apps.accounts.models import User
    from apps.accounts.tokens import AuthToken, AuthTokenPurpose

    _register(api_client, "reset@usam.test")
    user = User.objects.get(email="reset@usam.test")
    _, raw = AuthToken.issue(user, AuthTokenPurpose.PASSWORD_RESET)
    resp = api_client.post(
        "/api/v1/auth/reset-password", {"token": raw, "password": "brandnew123"}, format="json"
    )
    assert resp.status_code == 200
    user.refresh_from_db()
    assert user.check_password("brandnew123")
    # Token is single-use.
    resp2 = api_client.post(
        "/api/v1/auth/reset-password", {"token": raw, "password": "another123"}, format="json"
    )
    assert resp2.status_code == 400


def test_security_overview(auth_client):
    resp = auth_client.get("/api/v1/security")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert set(data.keys()) == {
        "passwordUpdatedAt",
        "twoFactorEnabled",
        "sessions",
        "loginHistory",
        "connectedAccounts",
        "apiKeys",
    }


def test_account_visibility_roundtrip(auth_client):
    get = auth_client.get("/api/v1/account/visibility")
    assert get.status_code == 200
    assert get.json()["data"]["visibility"] in {"public", "marketplace", "private", "matching_only"}
    post = auth_client.post("/api/v1/account/visibility", {"visibility": "private"}, format="json")
    assert post.json()["data"]["visibility"] == "private"
    bad = auth_client.post("/api/v1/account/visibility", {"visibility": "nope"}, format="json")
    assert bad.status_code == 400


def test_deletion_state(auth_client):
    get = auth_client.get("/api/v1/account/deletion")
    assert get.json()["data"]["requestedAt"] is None
    post = auth_client.post(
        "/api/v1/account/deletion", {"reason": "done", "confirmation": "DELETE"}, format="json"
    )
    assert post.json()["data"]["requestedAt"] is not None


def test_onboarding_and_completeness(auth_client, user):
    resp = auth_client.post(
        "/api/v1/onboarding", {"intent": "freelance", "answers": {}}, format="json"
    )
    assert resp.status_code == 200
    assert "completeness" in resp.json()["data"]
    user.refresh_from_db()
    assert user.onboarding_complete is True
    comp = auth_client.get("/api/v1/profile-completeness")
    assert "score" in comp.json()["data"]


def test_verifications_list_and_submit(auth_client):
    lst = auth_client.get("/api/v1/verifications")
    body = lst.json()["data"]
    assert set(body.keys()) == {"count", "next", "previous", "results"}
    assert len(body["results"]) == 5  # five tiers
    sub = auth_client.post("/api/v1/verifications/submit", {"id": "identity"}, format="json")
    assert sub.json()["data"]["status"] == "pending"
