"""Audit helper — append-only recording of sensitive actions."""

from __future__ import annotations

from .context import get_request_id, get_tenant_context
from .models import AuditLog


def record(
    action: str,
    *,
    resource_type: str = "",
    resource_id: str = "",
    before: dict | None = None,
    after: dict | None = None,
    reason: str = "",
    ip: str | None = None,
    actor=None,
) -> AuditLog:
    """`actor` (a user) overrides the middleware context, which is empty for JWT requests."""
    tenant = get_tenant_context()
    if actor is not None:
        actor_id, actor_type = str(getattr(actor, "uuid", actor.pk)), "user"
    else:
        actor_id, actor_type = tenant.actor_id or "", tenant.actor_type
    return AuditLog.objects.create(
        actor_id=actor_id,
        actor_type=actor_type,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        organization_id=tenant.organization_id or "",
        workspace_id=tenant.workspace_id or "",
        before=before,
        after=after,
        reason=reason,
        request_id=get_request_id(),
        ip=ip,
    )
