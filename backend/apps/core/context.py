"""
Request-scoped context (request id, correlation id, tenant/workspace/actor).

Uses contextvars so the context is available to services, repositories, events and
Celery tasks — not just the HTTP layer. This is the M0 foundation for multi-tenancy
(USAM_IMPLEMENTATION_PLAN 08) and correlation tracing (12).
"""

from __future__ import annotations

import contextvars
from dataclasses import dataclass

_request_id: contextvars.ContextVar[str] = contextvars.ContextVar("usam_request_id", default="")
_correlation_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "usam_correlation_id", default=""
)
_tenant: contextvars.ContextVar["TenantContext | None"] = contextvars.ContextVar(
    "usam_tenant", default=None
)


@dataclass(frozen=True)
class TenantContext:
    actor_id: str | None = None
    actor_type: str = "anonymous"  # user|agent|service|anonymous
    organization_id: str | None = None
    workspace_id: str | None = None


def set_request_id(value: str) -> None:
    _request_id.set(value)


def get_request_id() -> str:
    return _request_id.get()


def set_correlation_id(value: str) -> None:
    _correlation_id.set(value)


def get_correlation_id() -> str:
    return _correlation_id.get()


def set_tenant_context(ctx: TenantContext) -> None:
    _tenant.set(ctx)


def get_tenant_context() -> TenantContext:
    return _tenant.get() or TenantContext()


def clear() -> None:
    _request_id.set("")
    _correlation_id.set("")
    _tenant.set(None)
