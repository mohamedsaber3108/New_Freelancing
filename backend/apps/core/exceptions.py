"""
Custom DRF exception handler.

Produces the frontend error contract on every failure:

    {
      "success": false,
      "data": null,
      "message": "<human readable>",
      "errors": { "field": ["..."] } | null,
      "code": "<STABLE_MACHINE_CODE>",
      "request_id": "...",
      "timestamp": "..."
    }

The frontend `toApiError` maps `errors` -> `fieldErrors` and reads `code`/`status`.
Stable codes match 04_API_CONTRACT_PLAN / 06_API_CONTRACT_PLAN error catalog.
"""

from __future__ import annotations

import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from django.utils import timezone
from django_fsm import TransitionNotAllowed
from rest_framework import status as http_status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .context import get_request_id

logger = logging.getLogger("usam")

# DRF default_code / status -> stable USAM machine code.
_CODE_BY_STATUS = {
    400: "VALIDATION_ERROR",
    401: "AUTHENTICATION_REQUIRED",
    403: "AUTHORIZATION_DENIED",
    404: "RESOURCE_NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
}


class ConflictError(APIException):
    status_code = http_status.HTTP_409_CONFLICT
    default_detail = "Conflicting state."
    default_code = "CONFLICT"


class InvalidStateError(APIException):
    status_code = http_status.HTTP_409_CONFLICT
    default_detail = "Operation not allowed in the current state."
    default_code = "INVALID_STATE"


class IdempotencyConflict(APIException):
    status_code = http_status.HTTP_409_CONFLICT
    default_detail = "Duplicate request."
    default_code = "IDEMPOTENCY_CONFLICT"


class InvalidTransition(APIException):
    status_code = http_status.HTTP_409_CONFLICT
    default_detail = "This change is not allowed from the current state."
    default_code = "INVALID_TRANSITION"


def envelope_exception_handler(exc, context):
    if isinstance(exc, TransitionNotAllowed):
        exc = InvalidTransition()
    # Normalize Django-native exceptions DRF doesn't handle by default.
    if isinstance(exc, Http404):
        exc = APIException(detail="Not found.")
        exc.status_code = http_status.HTTP_404_NOT_FOUND
    elif isinstance(exc, DjangoPermissionDenied):
        exc = APIException(detail="Permission denied.")
        exc.status_code = http_status.HTTP_403_FORBIDDEN

    response = drf_exception_handler(exc, context)

    if response is None:
        # Unhandled -> 500, never leak internals.
        logger.exception("Unhandled exception", exc_info=exc)
        response = Response(status=http_status.HTTP_500_INTERNAL_SERVER_ERROR)

    status_code = response.status_code
    detail = response.data if hasattr(response, "data") else None

    message, field_errors = _split_message_and_errors(detail)
    code = _resolve_code(exc, status_code)

    response.data = {
        "success": False,
        # An exception may carry machine-readable context (e.g. the id of an approval request).
        "data": getattr(exc, "extra", None),
        "message": message,
        "errors": field_errors,
        "code": code,
        "request_id": get_request_id(),
        "timestamp": timezone.now().isoformat(),
    }
    return response


def _resolve_code(exc, status_code: int) -> str:
    explicit = getattr(exc, "default_code", None) or getattr(exc, "code", None)
    if explicit and str(explicit).isupper():
        return str(explicit)
    return _CODE_BY_STATUS.get(status_code, "INTERNAL_ERROR")


def _split_message_and_errors(detail):
    if detail is None:
        return "Internal server error", None
    if isinstance(detail, dict):
        if "detail" in detail:
            return str(detail["detail"]), None
        field_errors = {}
        for key, value in detail.items():
            field_errors[key] = [str(v) for v in value] if isinstance(value, list) else [str(value)]
        return "Validation failed", field_errors or None
    if isinstance(detail, list):
        return "; ".join(str(d) for d in detail), None
    return str(detail), None
