"""
Single-use, expiring, hashed tokens for email verification + password reset.

Tokens are stored hashed (never plaintext), are single-use, and expire. The raw token
is returned once to the caller (emailed to the user in real flows).
"""

from __future__ import annotations

import hashlib
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


def _hash(raw: str) -> str:
    return hashlib.sha256(f"{settings.SECRET_KEY}:{raw}".encode()).hexdigest()


class AuthTokenPurpose(models.TextChoices):
    EMAIL_VERIFICATION = "email_verification", "Email verification"
    PASSWORD_RESET = "password_reset", "Password reset"


class AuthToken(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="auth_tokens"
    )
    purpose = models.CharField(max_length=32, choices=AuthTokenPurpose.choices, db_index=True)
    token_hash = models.CharField(max_length=64, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_auth_token"
        indexes = [models.Index(fields=["purpose", "token_hash"])]

    @classmethod
    def issue(cls, user, purpose: str, ttl_minutes: int = 60) -> tuple["AuthToken", str]:
        raw = secrets.token_urlsafe(32)
        token = cls.objects.create(
            user=user,
            purpose=purpose,
            token_hash=_hash(raw),
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
        )
        return token, raw

    @classmethod
    def consume(cls, raw: str, purpose: str):
        """Validate + burn a token. Returns (user, state) where state matches the
        frontend EmailVerificationState-like vocabulary."""
        token = (
            cls.objects.filter(purpose=purpose, token_hash=_hash(raw))
            .select_related("user")
            .first()
        )
        if token is None:
            return None, "failed"
        if token.used_at is not None:
            return token.user, (
                "already_verified" if purpose == AuthTokenPurpose.EMAIL_VERIFICATION else "used"
            )
        if token.expires_at < timezone.now():
            return token.user, "expired"
        token.used_at = timezone.now()
        token.save(update_fields=["used_at", "updated_at"])
        return token.user, "verified"
