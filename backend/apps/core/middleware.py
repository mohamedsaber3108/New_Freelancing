"""
Request-scoped middleware:

- RequestContextMiddleware: assigns/propagates X-Request-ID + correlation id, exposes
  them on the response and in the context (for logs, events, tasks).
- TenantContextMiddleware: resolves tenant/workspace/actor context from the AUTHENTICATED
  identity (never from a client-supplied tenant id). Tenant enforcement lives in the
  policy engine + tenant-aware querysets; this only *establishes* the context.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
import uuid

from django.conf import settings

from . import context

access_log = logging.getLogger("usam.access")


def hashed_user_id(user) -> str:
    """A stable 16-hex pseudonym of the user id (HMAC with SECRET_KEY). Logs never carry the raw
    id, e-mail or name; the same user gives the same value, so a trace can still be followed."""
    if user is None or not getattr(user, "is_authenticated", False):
        return ""
    digest = hmac.new(settings.SECRET_KEY.encode(), str(user.pk).encode(), hashlib.sha256)
    return digest.hexdigest()[:16]


def route_name(request) -> str:
    """The URL pattern name (or the view name), never the raw path: no ids, no query string."""
    match = getattr(request, "resolver_match", None)
    if match is None:
        return "unmatched"
    return match.view_name or match.route or "unnamed"


class RequestContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        correlation_id = request.headers.get("X-Correlation-ID") or request_id
        context.set_request_id(request_id)
        context.set_correlation_id(correlation_id)
        request.request_id = request_id
        started = time.monotonic()
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        response["X-Correlation-ID"] = correlation_id
        if getattr(settings, "ACCESS_LOG_ENABLED", True):
            # Spec 13 task 5: one line per request with who (hashed), what (route name), how long.
            access_log.info(
                "request",
                extra={
                    "method": request.method,
                    "route": route_name(request),
                    "status": response.status_code,
                    "latency_ms": int((time.monotonic() - started) * 1000),
                    "user_hash": hashed_user_id(getattr(request, "user", None)),
                },
            )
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
