"""
Staff MFA (T5b, S-03): TOTP (RFC 6238) + one-time recovery codes.

No TOTP library is installed or listed in requirements, so RFC 6238 is implemented with the
standard library (HMAC-SHA1, 6 digits, 30 s step, +/-1 step window, constant-time compare).
A code is accepted once: `MfaDevice.last_used_step` only moves forward, through one
conditional UPDATE, so two parallel requests cannot both use the same code.

Secrets are Fernet-encrypted (`cryptography` is already in requirements/base.txt). Key env var:
`MFA_ENCRYPTION_KEY`. Recovery codes are stored as HMAC-SHA256 under SECRET_KEY, never in clear.

Enforcement is `settings.STAFF_MFA_REQUIRED` (default OFF). It covers staff and superusers.

First enrolment needs a one-time code a superuser issues out of band (`issue_enrolment_code`,
management command `issue_mfa_enrol_code` or the User admin action), so a password alone
cannot enrol. Bearer-token enrolment also needs a fresh step-up proof.

shortcut: no self-service disable/recovery-code regeneration endpoints exist (so no freshness to
add there); an admin deletes the MfaDevice row to reset. If those endpoints are added, they must
require the step-up token like enrolment does.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from datetime import timedelta
from urllib.parse import quote

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import DatabaseError, transaction
from django.utils import timezone

from .models import MfaDevice, MfaEnrolmentCode, MfaRecoveryCode

STEP_SECONDS = 30
DIGITS = 6
WINDOW = 1
RECOVERY_CODE_COUNT = 10
TOKEN_CLAIM = "mfa"  # refresh-token claim: issued after the second factor passed
_RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


# ── RFC 6238 ─────────────────────────────────────────────────────────────────
def generate_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def _hotp(secret_b32: str, counter: int) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8), casefold=True)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:][:4])[0] & 0x7FFFFFFF
    return str(value % 10**DIGITS).zfill(DIGITS)


def current_step(now: float | None = None) -> int:
    return int((time.time() if now is None else now) // STEP_SECONDS)


def totp_at(secret_b32: str, step: int) -> str:
    return _hotp(secret_b32, step)


def match_step(secret_b32: str, code: str, now: float | None = None) -> int | None:
    """Return the time step `code` matches inside the +/-WINDOW, else None (compares all)."""
    code = (code or "").strip().replace(" ", "")
    if len(code) != DIGITS or not code.isdigit():
        return None
    cur = current_step(now)
    matched = None
    for step in range(cur - WINDOW, cur + WINDOW + 1):
        if hmac.compare_digest(_hotp(secret_b32, step), code):
            matched = step
    return matched


def otpauth_uri(email: str, secret_b32: str) -> str:
    issuer = settings.STAFF_MFA_ISSUER
    label = quote(f"{issuer}:{email}")
    return (
        f"otpauth://totp/{label}?secret={secret_b32}&issuer={quote(issuer)}"
        f"&algorithm=SHA1&digits={DIGITS}&period={STEP_SECONDS}"
    )


# ── Secret encryption ────────────────────────────────────────────────────────
def _fernet() -> Fernet:
    key = settings.MFA_ENCRYPTION_KEY
    if not key:
        if not settings.MFA_ALLOW_KEY_FALLBACK:  # fail closed outside DEBUG/test
            raise ImproperlyConfigured("MFA_ENCRYPTION_KEY must be set for staff MFA.")
        key = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest())
    return Fernet(key)


def key_problem() -> str | None:
    """Why MFA cannot run safely, or None. Used by the startup check."""
    if settings.MFA_ENCRYPTION_KEY or settings.MFA_ALLOW_KEY_FALLBACK:
        return None
    if settings.STAFF_MFA_REQUIRED:
        return "STAFF_MFA_REQUIRED is on but MFA_ENCRYPTION_KEY is not set."
    try:
        if MfaDevice.objects.exists():
            return "MFA secrets exist but MFA_ENCRYPTION_KEY is not set."
    except DatabaseError:  # table not migrated yet (first migrate)
        return None
    return None


def _encrypt(secret_b32: str) -> str:
    return _fernet().encrypt(secret_b32.encode()).decode()


def _decrypt(token: str) -> str | None:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        return None


# ── Policy ───────────────────────────────────────────────────────────────────
def applies_to(user) -> bool:
    """True when MFA is switched on and `user` is staff/superuser."""
    return bool(
        settings.STAFF_MFA_REQUIRED
        and user is not None
        and getattr(user, "is_active", False)
        and (user.is_staff or user.is_superuser)
    )


def token_passed_mfa(token, user) -> bool:
    """True when `token` (refresh or access) carries the MFA claim and the user is enrolled."""
    return bool(token is not None and token.get(TOKEN_CLAIM) is True and has_confirmed_device(user))


def is_staff_user(user) -> bool:
    return bool(user.is_staff or user.is_superuser)


def has_confirmed_device(user) -> bool:
    return MfaDevice.objects.filter(user=user, confirmed_at__isnull=False).exists()


# ── Enrolment ────────────────────────────────────────────────────────────────
def start_enrolment(user) -> str | None:
    """Create (or replace an unconfirmed) device. Returns the secret, None if already enrolled."""
    secret = generate_secret()
    with transaction.atomic():
        device, created = MfaDevice.objects.select_for_update().get_or_create(
            user=user, defaults={"secret_enc": _encrypt(secret)}
        )
        if not created:
            if device.confirmed_at is not None:
                return None
            device.secret_enc = _encrypt(secret)
            device.last_used_step = 0
            device.save(update_fields=["secret_enc", "last_used_step", "updated_at"])
    return secret


def issue_enrolment_code(user, ttl_minutes: int | None = None) -> str:
    """Superuser-issued one-time code (returned once, stored hashed). Replaces unused ones."""
    ttl = settings.MFA_ENROL_CODE_TTL_MIN if ttl_minutes is None else ttl_minutes
    raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(12))
    with transaction.atomic():
        MfaEnrolmentCode.objects.filter(user=user, used_at__isnull=True).delete()
        MfaEnrolmentCode.objects.create(
            user=user,
            code_hash=_hash_code(raw),
            expires_at=timezone.now() + timedelta(minutes=ttl),
        )
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def _live_enrolment_codes(user, raw):
    return MfaEnrolmentCode.objects.filter(
        user=user,
        code_hash=_hash_code(raw if isinstance(raw, str) else ""),
        used_at__isnull=True,
        expires_at__gt=timezone.now(),
    )


def enrolment_code_valid(user, raw) -> bool:
    return _live_enrolment_codes(user, raw).exists()


def confirm_enrolment(user, code: str, enrol_code=None) -> list[str] | None:
    """Check the first code, burn the enrolment code, switch the device on, return recovery
    codes (shown once). Anything wrong returns None and changes nothing."""
    with transaction.atomic():
        device = MfaDevice.objects.select_for_update().filter(user=user).first()
        if device is None or device.confirmed_at is not None:
            return None
        secret = _decrypt(device.secret_enc)
        step = match_step(secret, code) if secret else None
        if step is None:
            return None
        # Single use: a replayed or parallel request updates 0 rows.
        if _live_enrolment_codes(user, enrol_code).update(used_at=timezone.now()) != 1:
            return None
        device.confirmed_at = timezone.now()
        device.last_used_step = step
        device.save(update_fields=["confirmed_at", "last_used_step", "updated_at"])
        return _issue_recovery_codes(user)


def _hash_code(code: str) -> str:
    norm = code.strip().replace("-", "").replace(" ", "").upper()
    return hmac.new(settings.SECRET_KEY.encode(), norm.encode(), hashlib.sha256).hexdigest()


def _issue_recovery_codes(user) -> list[str]:
    MfaRecoveryCode.objects.filter(user=user).delete()
    codes = []
    for _ in range(RECOVERY_CODE_COUNT):
        raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(10))
        MfaRecoveryCode.objects.create(user=user, code_hash=_hash_code(raw))
        codes.append(f"{raw[:5]}-{raw[5:]}")
    return codes


# ── Verification ─────────────────────────────────────────────────────────────
def verify_second_factor(user, otp) -> bool:
    """TOTP code (once per step) or an unused recovery code. False for anything else."""
    if not isinstance(otp, str) or not otp.strip():
        return False
    device = MfaDevice.objects.filter(user=user, confirmed_at__isnull=False).first()
    if device is None:
        return False
    secret = _decrypt(device.secret_enc)
    step = match_step(secret, otp) if secret else None
    if step is not None:
        # Atomic "only forward": a replayed (or parallel) code updates 0 rows.
        return (
            MfaDevice.objects.filter(pk=device.pk, last_used_step__lt=step).update(
                last_used_step=step
            )
            == 1
        )
    return (
        MfaRecoveryCode.objects.filter(
            user=user, code_hash=_hash_code(otp), used_at__isnull=True
        ).update(used_at=timezone.now())
        == 1
    )
