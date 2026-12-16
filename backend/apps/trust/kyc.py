"""
Identity verification providers (Spec 09 task 4).

`KycProvider` is the seam for an outside identity service. Only the manual staff-decision provider
exists: a person looks at the documents the user uploaded and decides. No paid provider is
wired in, and settings.KYC_PROVIDER accepts only names registered here.

A decision is always recorded with a reason (`VerificationDecision`) that the user can read on
their status page, and always by a staff member other than the case owner.
"""

from __future__ import annotations

from typing import Protocol

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.accounts.models import VerificationCase, VerificationStatus

from .models import VerificationDecision


class KycProvider(Protocol):
    name: str

    def record_decision(
        self, case: VerificationCase, *, approve: bool, reason: str, staff
    ) -> VerificationDecision:
        """Apply a decision to a pending case. The caller holds the row lock."""


class ManualStaffProvider:
    name = "manual"

    def record_decision(self, case, *, approve, reason, staff):
        case.status = VerificationStatus.VERIFIED if approve else VerificationStatus.REJECTED
        case.save(update_fields=["status", "updated_at"])
        return VerificationDecision.objects.create(
            case=case,
            decision="approve" if approve else "reject",
            reason=reason[:500],
            decided_by=staff,
            provider_name=self.name,
        )


_PROVIDERS: dict[str, KycProvider] = {"manual": ManualStaffProvider()}


def get_provider() -> KycProvider:
    name = getattr(settings, "KYC_PROVIDER", "manual")
    try:
        return _PROVIDERS[name]
    except KeyError:
        raise ImproperlyConfigured(
            f"Unknown KYC_PROVIDER {name!r}; use one of {sorted(_PROVIDERS)}"
        ) from None


def status_for(user) -> list[dict]:
    """The user's own verification cases with the latest staff reason."""
    out = []
    for case in user.verification_cases.prefetch_related("decisions"):
        decisions = list(case.decisions.all())  # newest first (model ordering)
        last = decisions[0] if decisions else None
        out.append(
            {
                "tier": case.tier,
                "status": case.status,
                "reason": last.reason if last else "",
                "decidedAt": last.created_at.isoformat() if last else None,
            }
        )
    return out
