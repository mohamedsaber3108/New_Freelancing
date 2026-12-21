"""Business OS rules (Spec 11 req 4): approvals, budgets, private pool, spend analytics.

Permissions come from `apps.core.authz.has_org_permission` (the role the member holds in that
organization). Money figures come from the ledger side of the base: a milestone counts as spent
when its payment intent succeeded AND the escrow transaction for that intent was posted.

shortcut: `Project` has no workspace/team column, so "by team" is not available; spend can be
grouped by project, engagement type (the closest thing to a category), provider and month. Add a
team dimension when Project gets a workspace link.
"""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from apps.core import audit
from apps.core.authz import has_org_permission
from apps.core.events import emit

from .models import (
    ApprovalPolicy,
    ApprovalRequest,
    ApprovalStatus,
    Budget,
    BudgetPeriod,
    BudgetScope,
    Membership,
    MembershipStatus,
)

ZERO = Decimal("0.00")


class ApprovalRequired(APIException):
    status_code = 409
    default_code = "APPROVAL_REQUIRED"
    default_detail = "This payment needs approval before it can be funded."

    def __init__(self, request_uuid: str):
        super().__init__()
        self.extra = {"approvalRequestId": request_uuid}


class BudgetExceeded(APIException):
    status_code = 409
    default_code = "BUDGET_EXCEEDED"
    default_detail = "This payment would pass the hard stop of a budget."

    def __init__(self, budget_name: str):
        super().__init__()
        self.extra = {"budget": budget_name}


# ── spend (the one source for budgets, analytics and the consolidated invoice) ─────────────
def spend_rows(org, *, since: datetime | None = None, until: datetime | None = None) -> list[dict]:
    """One row per milestone payment that settled and was posted to the ledger."""
    from apps.engagement.models import Milestone
    from apps.finance.models import LedgerTransaction, PaymentIntent, PaymentStatus

    milestones = {
        m["uuid"]: m
        for m in Milestone.objects.filter(project__organization=org).values(
            "uuid",
            "name",
            "project__uuid",
            "project__name",
            "project__engagement_type",
            "project__provider_name",
            "project__provider_id",
        )
    }
    if not milestones:
        return []
    intents = list(
        PaymentIntent.objects.filter(
            milestone_uuid__in=list(milestones), status=PaymentStatus.SUCCEEDED
        ).values("reference", "milestone_uuid", "amount", "currency")
    )
    posted = dict(
        LedgerTransaction.objects.filter(
            kind="escrow", reference__in=[i["reference"] for i in intents]
        ).values_list("reference", "created_at")
    )
    rows = []
    for i in intents:
        at = posted.get(i["reference"])
        if at is None or (since and at < since) or (until and at >= until):
            continue
        m = milestones[i["milestone_uuid"]]
        rows.append(
            {
                "date": at,
                "month": at.strftime("%Y-%m"),
                "amount": i["amount"],
                "currency": i["currency"],
                "milestone": m["name"],
                "projectId": str(m["project__uuid"]),
                "project": m["project__name"],
                "category": m["project__engagement_type"],
                "provider": m["project__provider_name"] or "",
                "providerId": m["project__provider_id"],
                "reference": i["reference"],
            }
        )
    rows.sort(key=lambda r: r["date"])
    return rows


def spend_by(rows: list[dict], dimension: str) -> list[dict]:
    key = {"provider": "provider", "category": "category", "month": "month", "project": "project"}[
        dimension
    ]
    totals: dict[tuple, Decimal] = defaultdict(lambda: ZERO)
    counts: dict[tuple, int] = defaultdict(int)
    for r in rows:
        k = (r[key] or "(none)", r["currency"])
        totals[k] += r["amount"]
        counts[k] += 1
    return [
        {"key": k[0], "currency": k[1], "amount": str(v), "payments": counts[k]}
        for k, v in sorted(totals.items())
    ]


def _safe(value) -> str:
    """Spreadsheet formula guard: these strings come from users."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def spend_csv(rows: list[dict]) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["date", "project", "milestone", "category", "provider", "amount", "currency"])
    for r in rows:
        w.writerow(
            [
                r["date"].date().isoformat(),
                _safe(r["project"]),
                _safe(r["milestone"]),
                _safe(r["category"]),
                _safe(r["provider"]),
                r["amount"],
                r["currency"],
            ]
        )
    return out.getvalue()


# ── budgets ────────────────────────────────────────────────────────────────────────────────
def _period_bounds(period: str, now: datetime) -> tuple[datetime | None, str]:
    if period == BudgetPeriod.MONTHLY:
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0), now.strftime("%Y-%m")
    if period == BudgetPeriod.QUARTERLY:
        q = (now.month - 1) // 3
        start = now.replace(month=q * 3 + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, f"{now.year}-Q{q + 1}"
    return None, "total"


def budget_status(budget: Budget, now: datetime | None = None, rows=None) -> dict:
    now = now or timezone.now()
    since, label = _period_bounds(budget.period, now)
    rows = rows if rows is not None else spend_rows(budget.organization, since=since)
    spent = sum(
        (
            r["amount"]
            for r in rows
            if r["currency"] == budget.currency
            and (
                budget.scope == BudgetScope.ORGANIZATION
                or r["projectId"] == str(budget.project.uuid)
            )
            and (since is None or r["date"] >= since)
        ),
        ZERO,
    )
    pct = float(spent / budget.amount * 100) if budget.amount else 0.0
    state = "ok"
    if budget.hard_stop and pct >= budget.hard_stop_pct:
        state = "stopped"
    elif pct >= budget.alert_pct:
        state = "alert"
    return {
        "id": str(budget.uuid),
        "name": budget.name,
        "scope": budget.scope,
        "projectId": str(budget.project.uuid) if budget.project_id else None,
        "amount": str(budget.amount),
        "currency": budget.currency,
        "period": budget.period,
        "periodLabel": label,
        "alertPct": budget.alert_pct,
        "hardStop": budget.hard_stop,
        "hardStopPct": budget.hard_stop_pct,
        "spent": str(spent),
        "percent": round(pct, 1),
        "state": state,
    }


def check_budgets(org, project, amount: Decimal, currency: str) -> None:
    """Raise BudgetExceeded when this payment would cross a hard stop; alert once at the alert %."""
    now = timezone.now()
    for budget in Budget.objects.filter(organization=org, is_active=True, currency=currency):
        if budget.scope == BudgetScope.PROJECT and budget.project_id != project.id:
            continue
        since, label = _period_bounds(budget.period, now)
        st = budget_status(budget, now)
        projected = (Decimal(st["spent"]) + amount) / budget.amount * 100 if budget.amount else 0
        if budget.hard_stop and projected > budget.hard_stop_pct:
            raise BudgetExceeded(budget.name)
        if projected >= budget.alert_pct and budget.last_alert_period != label:
            budget.last_alert_period = label
            budget.save(update_fields=["last_alert_period", "updated_at"])
            emit(
                "budget.alert",
                "budget",
                str(budget.uuid),
                {"name": budget.name, "percent": float(round(projected, 1)), "period": label},
            )


# ── approvals ──────────────────────────────────────────────────────────────────────────────
def policy_for(org, amount: Decimal, currency: str, action=ApprovalPolicy.ACTION_FUNDING):
    """The strictest active policy this amount reaches. A different currency always matches:
    there is no safe conversion here, so the cautious reading is to ask for approval."""
    best = None
    for p in ApprovalPolicy.objects.filter(organization=org, action=action, is_active=True):
        reaches = p.currency != currency or amount >= p.threshold
        if reaches and (best is None or p.threshold >= best.threshold):
            best = p
    return best


def can_decide(user, org, policy) -> bool:
    keys = set(policy.approver_roles or [])
    return Membership.objects.filter(
        user=user, organization=org, status=MembershipStatus.ACTIVE, role__key__in=keys
    ).exists()


def _open_request(user, org, policy, amount, currency, reference) -> ApprovalRequest:
    actor = user if getattr(user, "is_authenticated", False) else None
    with transaction.atomic():
        req = ApprovalRequest.objects.filter(
            organization=org, reference=reference, status=ApprovalStatus.PENDING
        ).first()
        if req is not None:
            return req
        req = ApprovalRequest.objects.create(
            organization=org,
            policy=policy,
            action=policy.action,
            reference=reference,
            amount=amount,
            currency=currency,
            requested_by=actor,
        )
        audit.record(
            "approval.requested",
            resource_type="approval_request",
            resource_id=str(req.uuid),
            after={"amount": str(amount), "currency": currency, "reference": reference},
            actor=actor,
        )
        emit("approval.requested", "approval_request", str(req.uuid), {"org": str(org.uuid)})
    return req


def enforce_funding(user, project, amount: Decimal, currency: str, reference: str) -> None:
    """Called before money moves. Returns when funding may go on; raises when it may not.

    Personal projects (no organization) are not governed here. For an organization project:
    a policy that matches needs an approved, unused request for this reference; budgets can
    stop it at the hard stop. Call it outside a transaction: the pending request it creates
    must survive the ApprovalRequired it raises.
    """
    org = project.organization
    if org is None:
        return
    policy = policy_for(org, amount, currency)
    approved = None
    if policy is not None:
        approved = ApprovalRequest.objects.filter(
            organization=org,
            reference=reference,
            action=policy.action,
            status=ApprovalStatus.APPROVED,
            consumed_at__isnull=True,
            amount=amount,
            currency=currency,
        ).first()
        if approved is None:
            raise ApprovalRequired(
                str(_open_request(user, org, policy, amount, currency, reference).uuid)
            )
    check_budgets(org, project, amount, currency)
    if approved is not None:
        # Atomic claim: two concurrent funding calls cannot both use one approval.
        used = ApprovalRequest.objects.filter(pk=approved.pk, consumed_at__isnull=True).update(
            consumed_at=timezone.now()
        )
        if not used:
            raise ApprovalRequired(str(approved.uuid))


@transaction.atomic
def decide(req_uuid, user, approve: bool, note: str = "") -> ApprovalRequest:
    from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

    req = (
        ApprovalRequest.objects.select_for_update(of=("self",))
        .select_related("organization", "policy")
        .filter(uuid=req_uuid)
        .first()
    )
    # A user who is not in the organization gets 404: the request is not revealed.
    if (
        req is None
        or not Membership.objects.filter(
            user=user, organization=req.organization, status=MembershipStatus.ACTIVE
        ).exists()
    ):
        raise NotFound("Approval request not found.")
    if req.policy is None or not can_decide(user, req.organization, req.policy):
        raise PermissionDenied("Your role cannot decide this request.")
    if req.requested_by_id == user.id:
        raise PermissionDenied("You cannot decide a request you made.")
    if req.status != ApprovalStatus.PENDING:
        raise ValidationError({"detail": "This request was already decided."})
    (req.approve if approve else req.reject)(user, note)
    req.save()
    audit.record(
        "approval.approved" if approve else "approval.rejected",
        resource_type="approval_request",
        resource_id=str(req.uuid),
        reason=note[:500],
        actor=user,
    )
    emit("approval.decided", "approval_request", str(req.uuid), {"approved": approve})
    return req


def manage_allowed(user, org) -> bool:
    """Who may set policies and budgets: members with finance.manage in that organization."""
    return has_org_permission(user, org.id, "finance.manage")
