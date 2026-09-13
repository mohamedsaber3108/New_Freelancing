"""
Request-scoped middleware:

- RequestContextMiddleware: assigns/propagates X-Request-ID + correlation id, exposes
  them on the response and in the context (for logs, events, tasks).
- TenantContextMiddleware: resolves tenant/workspace/actor context from the AUTHENTICATED
  identity (never from a client-supplied tenant id). Tenant enforcement lives in the
  policy engine + tenant-aware querysets; this only *establishes* the context.
"""

from __future__ import annotations

import uuid

from . import context


class RequestContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        correlation_id = request.headers.get("X-Correlation-ID") or request_id
        context.set_request_id(request_id)
        context.set_correlation_id(correlation_id)
        request.request_id = request_id
        try:
            response = self.get_response(request)
        finally:
            pass
        response["X-Request-ID"] = request_id
        response["X-Correlation-ID"] = correlation_id
        return response


class TenantContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # DRF authenticates lazily; resolve what Django's session auth already knows,
        # then services/permissions re-resolve from request.user for JWT-authenticated
        # requests. Never trust a client-provided org/workspace id here.
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            org_id = getattr(user, "organization_id", None)
            context.set_tenant_context(
                context.TenantContext(
                    actor_id=str(getattr(user, "uuid", user.pk)),
                    actor_type="user",
                    organization_id=str(org_id) if org_id else None,
                    workspace_id=None,
                )
            )
        else:
            context.set_tenant_context(context.TenantContext())
        try:
            return self.get_response(request)
        finally:
            context.clear()
