"""
Per-domain account-deletion consumers (Phase 13).

The deletion orchestration (`enforcement.orchestrate_account_deletion`) walks `DELETION_MATRIX`
and, for each domain, invokes the consumer registered here to perform the concrete action
(DELETE / ANONYMIZE / DETACH / RETAIN_RESTRICTED / BLOCK_UNTIL_RESOLVED). Each run is:

  - Idempotent     — a DeletionDomainExecution row per (request, domain); re-running skips `done`.
  - Auditable      — records action, status and affected row count.
  - Safe           — RETAIN_RESTRICTED domains are never deleted; blocking domains with open
                     obligations halt completion; unknown/absent models degrade to a no-op skip,
                     never an error that corrupts the run.
  - Non-destructive to legal/financial history (ledger/invoice/audit/contract are retained).

Consumers deliberately avoid hard imports of other apps' models at module load — they import
lazily and treat a missing model/table as "nothing to do here" so the legal app never couples
tightly to optional domains.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from django.db import transaction

from .deletion_matrix import DELETION_MATRIX


@dataclass
class DomainResult:
    status: str  # done | blocked | skipped | error
    affected: int = 0
    detail: str = ""


# A consumer takes the user and returns a DomainResult. Registered per domain name.
Consumer = Callable[[object], DomainResult]

_REGISTRY: dict[str, Consumer] = {}


def register(domain: str):
    def _wrap(fn: Consumer) -> Consumer:
        _REGISTRY[domain] = fn
        return fn

    return _wrap


def get_consumer(domain: str) -> Consumer | None:
    return _REGISTRY.get(domain)


# ── Generic helpers ──────────────────────────────────────────────────────────
def _skip(reason: str) -> DomainResult:
    return DomainResult(status="skipped", detail=reason)


def _retain(domain: str) -> DomainResult:
    # Immutable / legally-required record: explicitly preserved, never touched.
    return DomainResult(status="done", detail=f"retained ({domain}) — legally required")


# ── Blocking-obligation checks (BLOCK_UNTIL_RESOLVED domains) ─────────────────
def has_open_obligations(user) -> list[str]:
    """
    Return the list of blocking domains that currently have OPEN obligations for this user.
    Empty list ⇒ safe to complete deletion. Best-effort per domain (absent model ⇒ not blocking).
    """
    blocking: list[str] = []

    # Open projects/engagements.
    try:
        from apps.engagement.models import Project  # type: ignore

        qs = Project.objects.filter(client=user)
        open_states = ["active", "in_progress", "funded", "open", "disputed"]
        if hasattr(Project, "status") and qs.filter(status__in=open_states).exists():
            blocking.append("projects")
    except Exception:  # noqa: BLE001 - model/table may not exist in all builds
        pass

    # Open disputes.
    try:
        from apps.engagement.models import Dispute  # type: ignore

        if Dispute.objects.filter(status__in=["open", "in_review"]).filter(raised_by=user).exists():
            blocking.append("disputes")
    except Exception:  # noqa: BLE001
        pass

    # Pending payouts.
    try:
        from apps.finance.models import Payout  # type: ignore

        if (
            Payout.objects.filter(status__in=["pending", "processing", "requested"])
            .filter(payee=user)
            .exists()
        ):
            blocking.append("payouts")
    except Exception:  # noqa: BLE001
        pass

    return blocking


# ── Domain consumers ─────────────────────────────────────────────────────────
@register("sessions")
def _sessions(user) -> DomainResult:
    try:
        from django.utils import timezone

        from apps.accounts.models import UserSession  # type: ignore

        n = UserSession.objects.filter(user=user, revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )
        return DomainResult(status="done", affected=n, detail="sessions revoked")
    except Exception:  # noqa: BLE001
        return _skip("no session model")


@register("marketing_preferences")
def _marketing_prefs(user) -> DomainResult:
    from .models import MarketingPreference

    n, _ = MarketingPreference.objects.filter(user=user).delete()
    return DomainResult(status="done", affected=n, detail="marketing preferences deleted")


@register("ai_memory")
def _ai_memory(user) -> DomainResult:
    try:
        from apps.ai.models import AIMemory  # type: ignore

        n, _ = AIMemory.objects.filter(user=user).delete()
        return DomainResult(status="done", affected=n, detail="ai memory deleted")
    except Exception:  # noqa: BLE001
        return _skip("no ai memory model")


@register("ai_conversations")
def _ai_conversations(user) -> DomainResult:
    try:
        from apps.ai.models import Conversation  # type: ignore

        n, _ = Conversation.objects.filter(user=user).delete()
        return DomainResult(status="done", affected=n, detail="ai conversations deleted")
    except Exception:  # noqa: BLE001
        return _skip("no ai conversation model")


@register("saved_items")
def _saved_items(user) -> DomainResult:
    try:
        from apps.discovery.models import SavedItem  # type: ignore

        n, _ = SavedItem.objects.filter(user=user).delete()
        return DomainResult(status="done", affected=n, detail="saved items deleted")
    except Exception:  # noqa: BLE001
        return _skip("no saved-item model")


@register("reviews")
def _reviews(user) -> DomainResult:
    """Anonymize authored reviews (keep the review, strip the author identity)."""
    try:
        from apps.trust.models import Review  # type: ignore

        qs = Review.objects.filter(author=user)
        n = 0
        for review in qs.iterator():
            if hasattr(review, "author_display"):
                review.author_display = "Former member"
            if hasattr(review, "author"):
                review.author = None
                review.save(update_fields=[f for f in ("author", "author_display")])
                n += 1
        return DomainResult(status="done", affected=n, detail="reviews anonymized")
    except Exception:  # noqa: BLE001
        return _skip("no review model / not nullable")


@register("identity")
def _identity(user) -> DomainResult:
    """Anonymize core identity fields in place (never deleted — keeps FK integrity)."""
    changed = []
    try:
        if hasattr(user, "first_name"):
            user.first_name = ""
            changed.append("first_name")
        if hasattr(user, "last_name"):
            user.last_name = ""
            changed.append("last_name")
        if changed:
            user.save(update_fields=changed)
        return DomainResult(status="done", affected=1, detail=f"anonymized {', '.join(changed)}")
    except Exception:  # noqa: BLE001
        return _skip("identity not anonymizable")


# ── Dispatcher ────────────────────────────────────────────────────────────────
def execute_domain(user, domain: str, action: str) -> DomainResult:
    """
    Run the registered consumer for `domain`. RETAIN_RESTRICTED and BLOCK_UNTIL_RESOLVED are
    handled by policy here (not by individual consumers): retained domains are preserved; blocking
    domains are the orchestrator's responsibility and should already be clear by the time we run.
    """
    if action == "RETAIN_RESTRICTED":
        return _retain(domain)
    if action == "BLOCK_UNTIL_RESOLVED":
        # Reached only when obligations are already resolved (checked earlier) — nothing to erase
        # beyond detaching the (now closed) records; treat as retained/closed.
        return DomainResult(status="done", detail=f"{domain}: obligations resolved; retained")

    consumer = get_consumer(domain)
    if consumer is None:
        # No in-process consumer for this domain yet → leave for the event-driven owner.
        return _skip(f"no in-process consumer for '{domain}' (dispatched via event)")
    try:
        with transaction.atomic():
            return consumer(user)
    except Exception as exc:  # noqa: BLE001
        return DomainResult(status="error", detail=str(exc)[:200])


def all_domains() -> list[tuple[str, str]]:
    """(domain, action) pairs from the matrix, in a stable order."""
    return list(DELETION_MATRIX.items())
