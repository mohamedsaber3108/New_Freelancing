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
) -> AuditLog:
    tenant = get_tenant_context()
    return AuditLog.objects.create(
        actor_id=tenant.actor_id or "",
        actor_type=tenant.actor_type,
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
