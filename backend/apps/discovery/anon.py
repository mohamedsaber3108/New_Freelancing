"""Anonymous discovery sessions (Spec 11 req 1.3).

A visitor who is not logged in can start intake. The session is stored without a user, with an
expiry, and the browser keeps a signed claim key. After registering, the new account sends the
key to `claim_discovery_session` and the session (and its brief) becomes theirs.

Retention: an unclaimed session is deleted once `settings.DISCOVERY_ANON_RETENTION_HOURS` pass.
`purge_expired` runs on every anonymous start (bounded batch) and from the management command,
so the text a visitor typed is not kept forever even when nobody runs a scheduler.
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone

from .models import DiscoverySession

SALT = "discovery.claim.v1"
PURGE_BATCH = 200


def retention() -> timedelta:
    return timedelta(hours=max(1, int(settings.DISCOVERY_ANON_RETENTION_HOURS)))


def claim_key_for(session: DiscoverySession) -> str:
    """A signed, expiring key. It proves the holder started this session; it is not a login."""
    return signing.dumps({"s": str(session.uuid)}, salt=SALT)


def start_anonymous(problem) -> tuple[DiscoverySession, str]:
    purge_expired()
    session = DiscoverySession.objects.create(
        user=None, problem=problem, expires_at=timezone.now() + retention()
    )
    return session, claim_key_for(session)


class ClaimError(Exception):
    """The key is invalid, expired, or already used."""


@transaction.atomic
def claim_discovery_session(user, key: str) -> DiscoverySession:
    try:
        data = signing.loads(key, salt=SALT, max_age=int(retention().total_seconds()))
    except signing.BadSignature as exc:  # includes SignatureExpired
        raise ClaimError("invalid or expired key") from exc
    session = (
        DiscoverySession.objects.select_for_update(of=("self",))
        .select_related("problem")
        .filter(uuid=data.get("s"))
        .first()
    )
    if session is None:
        raise ClaimError("session not found")
    if session.user_id is not None:
        if session.user_id == user.id:
            return session  # claiming twice is a no-op, not an error
        raise ClaimError("session already claimed")
    if session.expires_at and session.expires_at < timezone.now():
        raise ClaimError("session expired")
    session.user = user
    session.expires_at = None
    session.claimed_at = timezone.now()
    session.save(update_fields=["user", "expires_at", "claimed_at", "updated_at"])
    problem = session.problem
    problem.user = user
    problem.save(update_fields=["user", "updated_at"])
    return session


def purge_expired(limit: int = PURGE_BATCH) -> int:
    """Delete unclaimed sessions past their expiry, with their problem text. Returns the count."""
    ids = list(
        DiscoverySession.objects.filter(
            user__isnull=True, expires_at__lt=timezone.now()
        ).values_list("problem_id", flat=True)[:limit]
    )
    if not ids:
        return 0
    from .models import Problem

    _, per_model = Problem.objects.filter(pk__in=ids, user__isnull=True).delete()
    return per_model.get(Problem._meta.label, 0)
