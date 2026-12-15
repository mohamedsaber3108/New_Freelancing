"""Money actions that need a second staff approver (Spec 12, requirement 3).

A refund is executed only after one staff user asks (the maker) and a different staff user
approves (the checker). The executor runs inside the checker's transaction, so the money moves
only if the approval is saved. Registered once from `FinanceConfig.ready`.
"""

from __future__ import annotations

from apps.core import staff_actions
from apps.core.models import MakerChecker

from . import governance
from .models import RefundCase

REFUND_EXECUTE = "refund.execute"


def _execute_refund(row: MakerChecker) -> dict:
    case = RefundCase.objects.select_for_update().filter(uuid=row.resource_id).first()
    if case is None:
        raise staff_actions.MakerCheckerError("Refund case not found.")
    try:
        attempt = governance.execute_refund(case)
    except ValueError as exc:
        raise staff_actions.MakerCheckerError(str(exc)) from None
    case.refresh_from_db()
    return {"attempt": str(attempt.uuid), "status": case.status, "amount": str(attempt.amount)}


def register() -> None:
    staff_actions.register_executor(REFUND_EXECUTE, "finance.manage", _execute_refund)


def request_refund_execution(case: RefundCase, *, maker, reason: str) -> MakerChecker:
    """Open the request. The case must already be approved by the policy engine."""
    if case.status not in ("approved", "partial"):
        raise staff_actions.MakerCheckerError("Refund case is not approved for execution.")
    return staff_actions.propose(
        REFUND_EXECUTE,
        maker=maker,
        reason=reason,
        resource_type="refund_case",
        resource_id=case.uuid,
        payload={"amount": str(case.amount_approved), "currency": case.currency},
    )
