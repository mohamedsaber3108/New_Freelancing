"""Auth backend that refuses password sign-in for a locked email (Django admin entrance)."""

from __future__ import annotations

from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import PermissionDenied

from . import lockout


class LockoutModelBackend(ModelBackend):
    """ModelBackend + lockout. PermissionDenied makes `authenticate()` stop trying the
    remaining backends (so allauth's backend cannot be used to get around the lock)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = username or kwargs.get("email") or ""
        if password is not None and lockout.is_locked(email):
            raise PermissionDenied("Account temporarily locked.")
        return super().authenticate(request, username=username, password=password, **kwargs)
