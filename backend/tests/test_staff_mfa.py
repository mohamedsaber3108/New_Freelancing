"""T5b staff MFA: RFC 6238 vectors, enrolment, login (API, Google, admin), recovery, lockout."""

import time
from unittest import mock

import pytest
from django.conf import settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import mfa
from apps.accounts.models import LoginEvent, MfaDevice, MfaRecoveryCode, Role
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

PW = "testpass12345"
START = "/api/v1/auth/mfa/enrol/start"
CONFIRM = "/api/v1/auth/mfa/enrol/confirm"
LOGIN = "/api/v1/auth/login"
# RFC 6238 appendix B secret ("12345678901234567890") in base32.
RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


@pytest.fixture
def mfa_on(settings):
    settings.STAFF_MFA_REQUIRED = True


def _staff():
    return UserFactory(role=Role.PLATFORM_ADMIN, is_staff=True, is_superuser=True)


def _enrol(client, user):
    """Enrol through the API with email+password; returns (secret, recovery_codes)."""
    cred = {"email": user.email, "password": PW}
    secret = client.post(START, cred, format="json").json()["data"]["secret"]
    code = mfa.totp_at(secret, mfa.current_step())
    res = client.post(CONFIRM, {**cred, "code": code}, format="json")
    assert res.status_code == 200
    return secret, res.json()["data"]["recoveryCodes"]


def _next_code(secret):
    """A valid code for a step later than any used so far (clock shifted +1 step)."""
    return mfa.totp_at(secret, mfa.current_step() + 1)


# ── RFC 6238 ─────────────────────────────────────────────────────────────────
def test_rfc6238_sha1_vectors():
    for t, expected in [(59, "287082"), (1111111109, "081804"), (20000000000, "353130")]:
        assert mfa.totp_at(RFC_SECRET, t // 30) == expected


def test_window_is_plus_minus_one_step():
    now = 1_700_000_000
    step = mfa.current_step(now)
    for offset, ok in [(-2, False), (-1, True), (0, True), (1, True), (2, False)]:
        got = mfa.match_step(RFC_SECRET, mfa.totp_at(RFC_SECRET, step + offset), now)
        assert (got is not None) is ok
    assert mfa.match_step(RFC_SECRET, "12345", now) is None
    assert mfa.match_step(RFC_SECRET, "abcdef", now) is None


# ── Enrolment ────────────────────────────────────────────────────────────────
def test_enrol_stores_encrypted_secret_and_returns_uri(api_client):
    staff = _staff()
    res = api_client.post(START, {"email": staff.email, "password": PW}, format="json")
    data = res.json()["data"]
    assert res.status_code == 200
    assert data["otpauthUri"].startswith("otpauth://totp/")
    assert data["secret"] in data["otpauthUri"]
    assert data["secret"] not in MfaDevice.objects.get(user=staff).secret_enc


def test_enrol_wrong_code_is_refused_and_counts_as_failed_login(api_client):
    staff = _staff()
    cred = {"email": staff.email, "password": PW}
    api_client.post(START, cred, format="json")
    res = api_client.post(CONFIRM, {**cred, "code": "000000"}, format="json")
    assert res.status_code == 400
    assert LoginEvent.objects.filter(email=staff.email, result="failed").count() == 1
    assert MfaDevice.objects.get(user=staff).confirmed_at is None


def test_enrol_refused_for_non_staff_and_bad_password(api_client, user):
    assert (
        api_client.post(START, {"email": user.email, "password": PW}, format="json").status_code
        == 403
    )
    staff = _staff()
    bad = api_client.post(START, {"email": staff.email, "password": "nope"}, format="json")
    assert bad.status_code == 400


def test_enrol_cannot_replace_a_confirmed_device(api_client):
    staff = _staff()
    _enrol(api_client, staff)
    again = api_client.post(START, {"email": staff.email, "password": PW}, format="json")
    assert again.status_code == 409


def test_enrol_with_bearer_token_works_without_password():
    staff = _staff()
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(staff).access_token}")
    assert c.post(START, {}, format="json").status_code == 200


# ── Switch OFF (default) ─────────────────────────────────────────────────────
def test_default_setting_is_off_and_staff_login_needs_no_code(api_client):
    assert settings.STAFF_MFA_REQUIRED is False
    staff = _staff()
    assert (
        api_client.post(LOGIN, {"email": staff.email, "password": PW}, format="json").status_code
        == 200
    )


# ── JWT login (switch ON) ────────────────────────────────────────────────────
@pytest.mark.security
def test_staff_without_device_cannot_sign_in(api_client, mfa_on):
    staff = _staff()
    res = api_client.post(LOGIN, {"email": staff.email, "password": PW}, format="json")
    assert res.status_code == 403
    assert "accessToken" not in res.content.decode()
    assert "التحقق بخطوتين" in res.content.decode()


@pytest.mark.security
def test_staff_login_needs_code_then_succeeds_and_replay_is_refused(api_client, mfa_on):
    staff = _staff()
    secret, _ = _enrol(api_client, staff)
    cred = {"email": staff.email, "password": PW}
    missing = api_client.post(LOGIN, cred, format="json")
    assert missing.status_code == 403 and "mfa_required" in missing.content.decode()
    code = _next_code(secret)
    with mock.patch.object(mfa.time, "time", return_value=time.time() + 30):
        ok = api_client.post(LOGIN, {**cred, "otp": code}, format="json")
        assert ok.status_code == 200
        replay = api_client.post(LOGIN, {**cred, "otp": code}, format="json")
        assert replay.status_code == 403
        assert "mfa_invalid" in replay.content.decode()


@pytest.mark.security
def test_normal_users_never_asked_for_a_code(api_client, user, mfa_on):
    assert (
        api_client.post(LOGIN, {"email": user.email, "password": PW}, format="json").status_code
        == 200
    )


@pytest.mark.security
def test_wrong_codes_count_toward_lockout(api_client, mfa_on):
    staff = _staff()
    _enrol(api_client, staff)
    cred = {"email": staff.email, "password": PW}
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        assert api_client.post(LOGIN, {**cred, "otp": "000000"}, format="json").status_code == 403
    locked = api_client.post(LOGIN, {**cred, "otp": "000000"}, format="json")
    assert locked.status_code == 429


# ── Recovery codes ───────────────────────────────────────────────────────────
@pytest.mark.security
def test_recovery_code_works_once_and_is_stored_hashed(api_client, mfa_on):
    staff = _staff()
    _, codes = _enrol(api_client, staff)
    assert len(codes) == mfa.RECOVERY_CODE_COUNT
    raw = codes[0].replace("-", "")
    assert not MfaRecoveryCode.objects.filter(code_hash__icontains=raw).exists()
    cred = {"email": staff.email, "password": PW}
    assert api_client.post(LOGIN, {**cred, "otp": codes[0]}, format="json").status_code == 200
    assert api_client.post(LOGIN, {**cred, "otp": codes[0]}, format="json").status_code == 403
    assert (
        api_client.post(LOGIN, {**cred, "otp": codes[1].lower()}, format="json").status_code == 200
    )


# ── Google sign-in ───────────────────────────────────────────────────────────
@pytest.mark.security
def test_google_sign_in_for_staff_needs_the_code_too(api_client, mfa_on, settings):
    settings.SOCIALACCOUNT_PROVIDERS["google"]["APP"]["client_id"] = "cid"
    staff = _staff()
    claims = {"email": staff.email, "email_verified": True}
    with mock.patch("apps.accounts.views._verify_google_id_token", return_value=claims):
        res = api_client.post("/api/v1/auth/google", {"idToken": "x"}, format="json")
        assert res.status_code == 403
        assert "accessToken" not in res.content.decode()
        secret, _ = _enrol(api_client, staff)
        body = {"idToken": "x", "otp": _next_code(secret)}
        with mock.patch.object(mfa.time, "time", return_value=time.time() + 30):
            assert api_client.post("/api/v1/auth/google", body, format="json").status_code == 200


# ── Django admin ─────────────────────────────────────────────────────────────
@pytest.mark.security
def test_admin_login_needs_code_when_on(client, api_client, mfa_on):
    staff = _staff()
    secret, _ = _enrol(api_client, staff)
    login = "/" + settings.ADMIN_URL + "login/"
    client.post(login, {"username": staff.email, "password": PW})
    assert "_auth_user_id" not in client.session
    client.post(login, {"username": staff.email, "password": PW, "otp": "000000"})
    assert "_auth_user_id" not in client.session
    assert LoginEvent.objects.filter(email=staff.email, result="failed").exists()
    with mock.patch.object(mfa.time, "time", return_value=time.time() + 30):
        client.post(login, {"username": staff.email, "password": PW, "otp": _next_code(secret)})
    assert client.session["_auth_user_id"] == str(staff.pk)


def test_admin_login_page_shows_the_code_field(client):
    res = client.get("/" + settings.ADMIN_URL + "login/")
    assert res.status_code == 200
    assert b'name="otp"' in res.content


def test_admin_login_unchanged_when_off(client):
    staff = _staff()
    client.post("/" + settings.ADMIN_URL + "login/", {"username": staff.email, "password": PW})
    assert client.session["_auth_user_id"] == str(staff.pk)
