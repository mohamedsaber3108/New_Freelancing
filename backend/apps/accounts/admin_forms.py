"""Django admin login with the staff second factor (T5b)."""

from __future__ import annotations

from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from apps.core import audit

from . import lockout, mfa
from .mfa_messages import MESSAGES


class MfaAdminAuthenticationForm(AdminAuthenticationForm):
    """Admin login form + `otp` (authenticator code or recovery code).

    The field is optional in the form so a staff user with MFA still off is not blocked; it is
    enforced in `clean()` when `STAFF_MFA_REQUIRED` is on. Wrong codes count toward lockout.
    """

    otp = forms.CharField(
        label=mark_safe(  # noqa: S308 - constant markup
            '<span lang="en" dir="ltr">Authenticator code</span> '
            '<span lang="ar" dir="rtl">رمز التحقق</span>'
        ),
        required=False,
        strip=True,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "dir": "ltr",
                "lang": "en",
            }
        ),
    )

    def clean(self):
        # Lockout first, before the password or the code is looked at (shared with the API).
        email = str(self.data.get("username", "")).strip()
        if lockout.is_locked(email):
            lockout.record_event(self.request, email, None, "blocked")
            raise forms.ValidationError(self._both("locked"), code="locked")
        cleaned = super().clean()
        user = self.get_user()
        if user is not None and lockout.is_locked(user.email):
            # The typed username may differ from the stored email (case, alias): check both.
            lockout.record_event(self.request, user.email, user, "blocked")
            raise forms.ValidationError(self._both("locked"), code="locked")
        if user is None or not mfa.applies_to(user):
            return cleaned
        if not mfa.has_confirmed_device(user):
            raise forms.ValidationError(self._both("mfa_enrolment_required"), code="mfa")
        otp = cleaned.get("otp") or ""
        if not otp:
            raise forms.ValidationError(self._both("mfa_required"), code="mfa")
        if not mfa.verify_second_factor(user, otp):
            lockout.record_event(self.request, user.email, user, "failed")
            audit.record("auth.mfa.failed", resource_type="user", resource_id=str(user.uuid))
            raise forms.ValidationError(self._both("mfa_invalid"), code="mfa")
        audit.record("auth.mfa.ok", resource_type="user", resource_id=str(user.uuid))
        return cleaned

    @staticmethod
    def _both(code: str):
        """Two separate elements, each with its own language and direction."""
        return format_html(
            '<span lang="en" dir="ltr">{}</span> <span lang="ar" dir="rtl">{}</span>',
            MESSAGES[code]["en"],
            MESSAGES[code]["ar"],
        )
