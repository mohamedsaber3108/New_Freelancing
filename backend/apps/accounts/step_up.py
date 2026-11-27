"""
Step-up (recent re-authentication) for money-moving actions (T5, S-04 / PAY-03).

`POST /api/v1/auth/step-up {password}` returns a short-lived signed proof bound to the user.
The client sends it back in the `X-Step-Up-Token` header; `StepUpPermission` turns that into
`context["step_up_verified"]` for the policy engine, which until now nobody ever set.
Stateless (django signing), so no table, no migration and no shared cache is needed.

shortcut: password re-auth only; TOTP/recovery codes (MFA) are a separate follow-up task.
"""

from __future__ import annotations

from django.conf import settings
from django.core import signing

HEADER = "HTTP_X_STEP_UP_TOKEN"
_SALT = "usam.step_up.v1"


def issue(user) -> str:
    return signing.dumps({"uid": str(user.uuid)}, salt=_SALT)


def is_verified(user, token: str | None) -> bool:
    if not token or not getattr(user, "is_authenticated", False):
        return False
    try:
        data = signing.loads(token, salt=_SALT, max_age=settings.STEP_UP_TTL_SECONDS)
    except signing.BadSignature:  # includes SignatureExpired
        return False
    return data.get("uid") == str(user.uuid)
