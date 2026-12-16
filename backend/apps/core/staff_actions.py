"""
Guard for every staff write endpoint (Spec 12, task 1).

`@sensitive(permission, action=...)` wraps a view's `post`/`put`/`patch`/`delete`. In order it:

1. checks the caller is an active staff user whose platform role holds `permission`;
2. checks the MFA claim when `STAFF_MFA_REQUIRED` is on (same rule as the staff API);
3. requires a fresh step-up proof (`X-Step-Up-Token`) when `step_up=True`;
4. requires a written `reason` in the body when `reason_required=True`;
5. runs the handler inside one transaction and, on a 2xx answer, writes one audit row with the
   before/after the handler reported through `request.staff_action.change(...)`. A 4xx answer
   rolls the transaction back and writes nothing.

The audit row is written in the same transaction as the change, so there is no change without a
row and no row without a change. `MakerChecker` (apps.core.models) adds a second approver for
money actions: see `propose` and `decide` below.

shortcut: `before`/`after` come from the handler. A handler that reports nothing still gets a
row (status code only); the test `test_staff_write_guard` lists every staff write route and fails
on one that is not wrapped.
"""

from __future__ import annotations

import functools
from typing import Callable

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from . import audit
from .models import MakerChecker
from .permissions_catalog import PLATFORM_ROLE_PERMISSIONS

MAX_REASON = 2000
SENSITIVE_ATTR = "__staff_sensitive__"


class StaffAction:
    """Per-request scratch the handler fills so the guard can write the audit row."""

    def __init__(self, reason: str):
        self.reason = reason
        self.resource_type = ""
        self.resource_id = ""
        self.before: dict | None = None
        self.after: dict | None = None

    def change(self, *, resource_type, resource_id, before=None, after=None) -> None:
        self.resource_type = resource_type
        self.resource_id = str(resource_id)
        self.before = before
        self.after = after


def _check_staff(request, permission: str) -> None:
    user = request.user
    if not user or not user.is_authenticated or not user.is_staff or not user.is_active:
        raise PermissionDenied("Staff access is required.")
    if permission not in PLATFORM_ROLE_PERMISSIONS.get(getattr(user, "role", "guest"), []):
        raise PermissionDenied("You do not have permission to perform this action.")
    from apps.accounts import mfa  # late import: accounts imports core

    if mfa.applies_to(user) and not mfa.token_passed_mfa(request.auth, user):
        raise PermissionDenied("Staff MFA is required.")


def _check_step_up(request) -> None:
    from apps.accounts import step_up
    from apps.accounts.permissions import StepUpRequired

    if not step_up.is_verified(request.user, request.META.get(step_up.HEADER)):
        raise StepUpRequired()


def read_reason(request, required: bool) -> str:
    data = request.data if hasattr(request.data, "get") else {}
    reason = str(data.get("reason") or "").strip()
    if len(reason) > MAX_REASON:
        raise ValidationError({"reason": "Too long."})
    if required and not reason:
        raise ValidationError({"reason": "A reason is required."})
    return reason


def sensitive(
    permission: str,
    *,
    action: str | Callable,
    resource_type: str = "",
    reason_required: bool = True,
    step_up: bool = True,
) -> Callable:
    def decorate(handler):
        @functools.wraps(handler)
        def wrapper(self, request, *args, **kwargs):
            _check_staff(request, permission)
            if step_up:
                _check_step_up(request)
            reason = read_reason(request, reason_required)
            ctx = StaffAction(reason)
            request.staff_action = ctx
            with transaction.atomic():
                response = handler(self, request, *args, **kwargs)
                if response.status_code >= 400:
                    transaction.set_rollback(True)
                    return response
                audit.record(
                    action(self, request) if callable(action) else action,
                    resource_type=ctx.resource_type or resource_type,
                    resource_id=ctx.resource_id or str(kwargs.get("uuid", "")),
                    before=ctx.before,
                    after=ctx.after if ctx.after is not None else {"status": response.status_code},
                    reason=reason,
                    actor=request.user,
                    ip=request.META.get("REMOTE_ADDR") or None,
                )
            return response

        setattr(wrapper, SENSITIVE_ATTR, {"permission": permission, "action": action})
        return wrapper

    return decorate


# ── Maker / checker ──────────────────────────────────────────────────────────
class MakerCheckerError(Exception):
    """The request cannot be made or decided in its current state (maps to HTTP 409)."""


# action -> (permission needed to decide, executor(checker_row) -> dict)
_EXECUTORS: dict[str, tuple[str, Callable[[MakerChecker], dict]]] = {}


def register_executor(action: str, permission: str, fn: Callable[[MakerChecker], dict]) -> None:
    _EXECUTORS[action] = (permission, fn)


def decide_permission(action: str) -> str:
    return _EXECUTORS[action][0]


def propose(action, *, maker, reason, resource_type, resource_id, payload=None) -> MakerChecker:
    """Open a pending request. One pending request per (action, resource)."""
    if action not in _EXECUTORS:
        raise MakerCheckerError("Unknown action.")
    with transaction.atomic():
        if MakerChecker.objects.filter(
            action=action, resource_id=str(resource_id), status="pending"
        ).exists():
            raise MakerCheckerError("A request for this item is already waiting for approval.")
        return MakerChecker.objects.create(
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            payload=payload or {},
            maker=maker,
            maker_reason=reason,
        )


def decide(uuid, *, checker, approve: bool, reason: str) -> MakerChecker:
    """Approve (runs the executor) or reject. The checker must not be the maker.

    The executor runs in this transaction: if it raises, nothing is saved and the request stays
    pending.
    """
    with transaction.atomic():
        row = MakerChecker.objects.select_for_update().filter(uuid=uuid).first()
        if row is None:
            raise NotFound("Request not found.")
        needed = _EXECUTORS[row.action][0]
        if needed not in PLATFORM_ROLE_PERMISSIONS.get(getattr(checker, "role", "guest"), []):
            raise PermissionDenied("You do not have permission to decide this request.")
        if row.maker_id == checker.pk:
            raise PermissionDenied("A different staff user must approve this request.")
        if row.status != MakerChecker.Status.PENDING:
            raise MakerCheckerError("This request was already decided.")
        row.checker = checker
        row.checker_reason = reason
        row.decided_at = timezone.now()
        if approve:
            row.result = _EXECUTORS[row.action][1](row) or {}
            row.status = MakerChecker.Status.EXECUTED
        else:
            row.status = MakerChecker.Status.REJECTED
        row.save()
        return row
