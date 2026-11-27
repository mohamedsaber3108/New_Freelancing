"""T5b staff MFA: RFC 6238 vectors, enrolment, login (API, Google, admin), recovery, lockout."""

import time
from unittest import mock

import pytest
from cryptography.fernet import Fernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import mfa
from apps.accounts.apps import check_mfa_key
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
    cred = {"email": user.email, "password": PW, "enrolCode": mfa.issue_enrolment_code(user)}
    secret = client.post(START, cred, format="json").json()["data"]["secret"]
    code = mfa.totp_at(secret, mfa.current_step())
    res = client.post(CONFIRM, {**cred, "code": code}, format="json")
    assert res.status_code == 200
    return secret, res.json()["data"]["recoveryCodes"]


def _cred(user):
    return {"email": user.email, "password": PW, "enrolCode": mfa.issue_enrolment_code(user)}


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
    res = api_client.post(START, _cred(staff), format="json")
    data = res.json()["data"]
    assert res.status_code == 200
    assert data["otpauthUri"].startswith("otpauth://totp/")
    assert data["secret"] in data["otpauthUri"]
    assert data["secret"] not in MfaDevice.objects.get(user=staff).secret_enc


def test_enrol_wrong_code_is_refused_and_counts_as_failed_login(api_client):
    staff = _staff()
    cred = _cred(staff)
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
    assert again.status_code == 403
    # With a valid code the answer is the same generic one: enrolment state is not revealed.
    with_code = api_client.post(START, _cred(staff), format="json")
    assert with_code.status_code == 403
    assert with_code.json()["errors"]["code"] == again.json()["errors"]["code"]
    assert MfaDevice.objects.get(user=staff).confirmed_at is not None


@pytest.mark.security
def test_admin_login_lock_applies_to_mixed_case_username(client, api_client, mfa_on):
    staff = _staff()
    secret, _ = _enrol(api_client, staff)
    login = "/" + settings.ADMIN_URL + "login/"
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        client.post(login, {"username": staff.email, "password": PW, "otp": "000000"})
    with mock.patch.object(mfa.time, "time", return_value=time.time() + 30):
        res = client.post(
            login,
            {"username": staff.email.upper(), "password": PW, "otp": _next_code(secret)},
        )
    assert "_auth_user_id" not in client.session
    assert b"Too many failed attempts" in res.content
    assert b'lang="ar" dir="rtl"' in res.content


def _bearer(staff):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(staff).access_token}")
    return c


@pytest.mark.security
def test_enrol_with_bearer_needs_step_up_and_code():
    staff = _staff()
    c = _bearer(staff)
    body = {"enrolCode": mfa.issue_enrolment_code(staff)}
    stale = c.post(START, body, format="json")  # bearer alone is not fresh
    assert stale.status_code == 403 and "step_up_required" in stale.content.decode()
    bad = c.post(START, body, format="json", HTTP_X_STEP_UP_TOKEN="garbage")
    assert bad.status_code == 403
    token = c.post("/api/v1/auth/step-up", {"password": PW}, format="json").json()["data"]
    fresh = {"HTTP_X_STEP_UP_TOKEN": token["stepUpToken"]}
    nocode = c.post(START, {}, format="json", **fresh)
    assert nocode.status_code == 403 and "mfa_enrol_code_invalid" in nocode.content.decode()
    assert c.post(START, body, format="json", **fresh).status_code == 200


@pytest.mark.security
def test_enrol_needs_the_out_of_band_code_not_just_the_password(api_client):
    """Finding 1: a stolen password alone must not start or finish enrolment."""
    staff = _staff()
    pw_only = {"email": staff.email, "password": PW}
    assert api_client.post(START, pw_only, format="json").status_code == 403
    assert (
        api_client.post(
            START, {**pw_only, "enrolCode": "AAAA-BBBB-CCCC"}, format="json"
        ).status_code
        == 403
    )
    assert not MfaDevice.objects.filter(user=staff).exists()
    cred = _cred(staff)
    secret = api_client.post(START, cred, format="json").json()["data"]["secret"]
    code = mfa.totp_at(secret, mfa.current_step())
    assert api_client.post(CONFIRM, {**pw_only, "code": code}, format="json").status_code == 403
    assert api_client.post(CONFIRM, {**cred, "code": code}, format="json").status_code == 200


@pytest.mark.security
def test_enrol_code_is_single_use_expires_and_is_hashed(api_client):
    staff = _staff()
    raw = mfa.issue_enrolment_code(staff)
    from apps.accounts.models import MfaEnrolmentCode

    row = MfaEnrolmentCode.objects.get(user=staff)
    assert raw.replace("-", "") not in row.code_hash and len(row.code_hash) == 64
    row.expires_at = row.expires_at.replace(year=2000)
    row.save()
    cred = {"email": staff.email, "password": PW, "enrolCode": raw}
    assert api_client.post(START, cred, format="json").status_code == 403  # expired
    cred["enrolCode"] = mfa.issue_enrolment_code(staff)
    secret = api_client.post(START, cred, format="json").json()["data"]["secret"]
    code = mfa.totp_at(secret, mfa.current_step())
    assert api_client.post(CONFIRM, {**cred, "code": code}, format="json").status_code == 200
    MfaDevice.objects.filter(user=staff).delete()  # admin reset
    assert api_client.post(START, cred, format="json").status_code == 403  # already used


@pytest.mark.security
def test_enrol_failures_lock_out_and_codes_are_not_burned_by_bad_totp(api_client):
    staff = _staff()
    bad = {"email": staff.email, "password": PW, "enrolCode": "AAAA-BBBB-CCCC"}
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        assert api_client.post(START, bad, format="json").status_code == 403
    assert api_client.post(START, bad, format="json").status_code == 429
    good = {**bad, "enrolCode": mfa.issue_enrolment_code(staff)}
    assert api_client.post(START, good, format="json").status_code == 429


def test_enrol_endpoints_have_their_own_throttle_scope():
    from apps.accounts.views import MfaEnrolConfirmView, MfaEnrolStartView

    for view in (MfaEnrolStartView, MfaEnrolConfirmView):
        assert view.throttle_scope == "mfa_enrol"
    assert "mfa_enrol" in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]


def test_issue_command_prints_a_working_code_and_refuses_non_staff(api_client, user):
    from io import StringIO

    from django.core.management import call_command
    from django.core.management.base import CommandError

    staff = _staff()
    out = StringIO()
    call_command("issue_mfa_enrol_code", staff.email, stdout=out)
    assert mfa.enrolment_code_valid(staff, out.getvalue().strip())
    with pytest.raises(CommandError):
        call_command("issue_mfa_enrol_code", user.email)


# ── Encryption key (finding 3) ───────────────────────────────────────────────
@pytest.mark.security
def test_no_key_fallback_outside_debug_and_test(settings):
    settings.MFA_ENCRYPTION_KEY = ""
    settings.MFA_ALLOW_KEY_FALLBACK = False
    staff = _staff()
    with pytest.raises(ImproperlyConfigured):
        mfa.start_enrolment(staff)
    assert mfa.key_problem() is None  # MFA off and no secrets stored: nothing to protect
    settings.STAFF_MFA_REQUIRED = True
    assert "MFA_ENCRYPTION_KEY" in mfa.key_problem()
    settings.STAFF_MFA_REQUIRED = False
    settings.MFA_ALLOW_KEY_FALLBACK = True
    mfa.start_enrolment(staff)  # a secret now exists
    settings.MFA_ALLOW_KEY_FALLBACK = False
    assert "secrets exist" in mfa.key_problem()
    assert [e.id for e in check_mfa_key()] == ["accounts.E001"]
    settings.MFA_ENCRYPTION_KEY = Fernet.generate_key().decode()
    assert mfa.key_problem() is None and check_mfa_key() == []


# ── Refresh tokens (finding 5) ───────────────────────────────────────────────
REFRESH = "/api/v1/auth/refresh"


@pytest.mark.security
def test_old_staff_refresh_token_stops_working_once_mfa_is_required(api_client, settings):
    staff = _staff()
    old = str(RefreshToken.for_user(staff))  # minted while MFA was off
    assert (
        api_client.post(
            REFRESH, {"refreshToken": str(RefreshToken.for_user(staff))}, format="json"
        ).status_code
        == 200
    )
    settings.STAFF_MFA_REQUIRED = True
    assert api_client.post(REFRESH, {"refreshToken": old}, format="json").status_code == 401
    secret, _ = _enrol(api_client, staff)  # enrolled after the old token existed
    assert api_client.post(REFRESH, {"refreshToken": old}, format="json").status_code == 401
    cred = {"email": staff.email, "password": PW}
    with mock.patch.object(mfa.time, "time", return_value=time.time() + 30):
        session = api_client.post(LOGIN, {**cred, "otp": _next_code(secret)}, format="json")
    first = api_client.post(
        REFRESH, {"refreshToken": session.json()["data"]["refreshToken"]}, format="json"
    )
    assert first.status_code == 200
    again = api_client.post(
        REFRESH, {"refreshToken": first.json()["data"]["refreshToken"]}, format="json"
    )
    assert again.status_code == 200  # rotated token keeps the claim


def test_refresh_unchanged_for_non_staff_when_mfa_required(api_client, user, mfa_on):
    res = api_client.post(
        REFRESH, {"refreshToken": str(RefreshToken.for_user(user))}, format="json"
    )
    assert res.status_code == 200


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


@pytest.mark.security
def test_admin_login_wrong_codes_lock_out_before_password_and_code_are_checked(
    client, api_client, mfa_on
):
    staff = _staff()
    secret, _ = _enrol(api_client, staff)
    LoginEvent.objects.all().delete()
    login = "/" + settings.ADMIN_URL + "login/"
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        client.post(login, {"username": staff.email, "password": PW, "otp": "000000"})
    assert LoginEvent.objects.filter(email=staff.email, result="failed").count() == (
        settings.AUTH_LOCKOUT_FAILURES
    )
    # Locked now: even the right password and a right code are refused, and no code is spent.
    with mock.patch.object(mfa.time, "time", return_value=time.time() + 30):
        res = client.post(
            login, {"username": staff.email, "password": PW, "otp": _next_code(secret)}
        )
    assert "_auth_user_id" not in client.session
    assert b"Too many failed attempts" in res.content
    assert MfaDevice.objects.get(user=staff).last_used_step < mfa.current_step() + 1
    assert LoginEvent.objects.filter(email=staff.email, result="blocked").exists()


@pytest.mark.security
def test_enrol_wrong_password_counts_toward_lockout(api_client):
    staff = _staff()
    bad = {"email": staff.email, "password": "wrong-password"}
    for _ in range(settings.AUTH_LOCKOUT_FAILURES):
        assert api_client.post(START, bad, format="json").status_code == 400
    assert LoginEvent.objects.filter(email=staff.email, result="failed").count() == (
        settings.AUTH_LOCKOUT_FAILURES
    )
    assert api_client.post(START, _cred(staff), format="json").status_code == 429


@pytest.mark.security
def test_issue_enrol_code_admin_action_is_superuser_only():
    from django.contrib import admin as dj_admin
    from django.test import RequestFactory

    from apps.accounts.models import MfaEnrolmentCode, User

    target = _staff()
    model_admin = dj_admin.site._registry[User]
    model_admin.message_user = mock.Mock()
    request = RequestFactory().post("/")
    request.user = UserFactory(role=Role.PLATFORM_ADMIN, is_staff=True, is_superuser=False)
    model_admin.issue_mfa_enrol_code(request, User.objects.filter(pk=target.pk))
    assert "Only a superuser" in model_admin.message_user.call_args[0][1]
    assert not MfaEnrolmentCode.objects.filter(user=target).exists()


def test_issue_command_caps_ttl():
    from io import StringIO

    from django.core.management import call_command
    from django.core.management.base import CommandError

    staff = _staff()
    for bad in (61, 0, -5):
        with pytest.raises(CommandError):
            call_command("issue_mfa_enrol_code", staff.email, ttl_minutes=bad)
    out = StringIO()
    call_command("issue_mfa_enrol_code", staff.email, ttl_minutes=60, stdout=out)
    assert mfa.enrolment_code_valid(staff, out.getvalue().strip())


def test_production_settings_turn_the_key_fallback_off():
    import pathlib

    src = pathlib.Path(settings.BASE_DIR, "config/settings/production.py").read_text()
    assert "MFA_ALLOW_KEY_FALLBACK = False" in src
