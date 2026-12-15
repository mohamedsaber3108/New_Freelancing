"""Operational health endpoints (liveness / readiness)."""

from __future__ import annotations

from django.conf import settings
from django.db import connection
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response


@extend_schema(
    summary="Liveness probe", tags=["system"], responses={200: OpenApiResponse(description="Alive")}
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def health_live(request):
    """Process is alive. Never depends on external services."""
    return Response({"status": "live", "sha": settings.GIT_SHA})


@extend_schema(
    summary="Readiness probe",
    tags=["system"],
    responses={
        200: OpenApiResponse(description="Ready"),
        503: OpenApiResponse(description="Not ready"),
    },
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def health_ready(request):
    """Ready to serve — verifies the database connection."""
    checks = {"database": "ok"}
    ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:  # noqa: BLE001
        checks["database"] = "error"
        ok = False
    return Response(
        {"status": "ready" if ok else "not_ready", "checks": checks, "sha": settings.GIT_SHA},
        status=200 if ok else 503,
    )
