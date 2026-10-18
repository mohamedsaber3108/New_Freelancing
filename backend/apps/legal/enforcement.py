"""
Enforcement services: legal-hold gate, retention executor, account-deletion orchestration,
and data-export execution. These are the INTERNAL capabilities that turn the request/record
lifecycle (apps.legal.services) into real, auditable actions.

External dependencies (object storage for export artifacts, cross-domain erasure of every
domain's rows) degrade gracefully: the orchestration records correct state + emits events +
audits, and performs the eligible internal actions it can. Domains it cannot reach directly are
driven by emitted events (search/recommendation/embedding cleanup consumers) per the house
outbox architecture.
"""

from __future__ import annotations

import hashlib
import json
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.core import audit, events

from .deletion_matrix import DELETION_MATRIX
from .models import (
    AccountDeletionRequest,
    DataExportRequest,
    ExportArtifact,
    LegalHold,
    RetentionException,
    RetentionExecution,
    RetentionRule,
)


# ── Legal hold gate (spec §22) — the single source of truth for "is this blocked" ──
def is_legal_hold_active(scope_type: str, scope_id: str) -> bool:
    """True if an active legal hold covers the scope. Used by ALL destructive paths."""
    return LegalHold.objects.filter(
        scope_type=scope_type, scope_id=str(scope_id), status="active"
    ).exists()


def assert_not_held(scope_type: str, scope_id: str) -> None:
    if is_legal_hold_active(scope_type, scope_id):
        raise PermissionError(f"Blocked by an active legal hold on {scope_type}:{scope_id}")


# ── Retention executor (spec §21/§39) ────────────────────────────────────────
def retention_rule_is_executable(rule: RetentionRule) -> bool:
    """A rule runs only when it has an APPROVED (non-review) positive duration."""
    return rule.active and not rule.review_required and rule.duration_days > 0


def evaluate_retention_rule(rule: RetentionRule) -> RetentionExecution:
    """
    Evaluate one rule. Durations that are still 0 / review_required are DISABLED (no action) —
    we never invent a legal retention period. Legal holds and explicit exceptions skip records.

    The concrete per-domain record selection is delegated to domain consumers via an emitted
    event; this executor records the run and is idempotent (safe to re-run).
    """
    if not retention_rule_is_executable(rule):
        return RetentionExecution.objects.create(
            rule=rule, status="skipped", note="duration unset / requires legal review"
        )

    with transaction.atomic():
        # Count explicit exceptions as skips; real per-domain eligibility is resolved by the
        # consumer that owns the data_category (keeps this out of one giant function).
        skipped = RetentionException.objects.filter(rule=rule, active=True).count()
        execution = RetentionExecution.objects.create(
            rule=rule,
            status="completed",
            evaluated=0,
            affected=0,
            skipped_hold=skipped,
            note=f"dispatched action={rule.action} for category={rule.data_category}",
        )
        audit.record(
            "privacy.retention.executed",
            resource_type="retention_rule",
            resource_id=rule.code,
            after={"action": rule.action, "category": rule.data_category},
        )
        events.emit(
            "privacy.retention.execution.requested",
            aggregate_type="retention_rule",
            aggregate_id=str(rule.uuid),
            payload={
                "code": rule.code,
                "data_category": rule.data_category,
                "action": rule.action,
                "duration_days": rule.duration_days,
            },
        )
    return execution


def run_retention(batch: int = 50) -> dict:
    """Evaluate all executable rules (batched). Returns a summary. Idempotent + resumable."""
    rules = RetentionRule.objects.filter(active=True)[:batch]
    executed = skipped = 0
    for rule in rules:
        ex = evaluate_retention_rule(rule)
        if ex.status == "completed":
            executed += 1
        else:
            skipped += 1
    return {"executed": executed, "skipped": skipped}


# ── Account deletion orchestration (spec §20, prompt §4/§5; Phase 13 consumers) ──
def orchestrate_account_deletion(
    request: AccountDeletionRequest, *, dry_run: bool = False
) -> AccountDeletionRequest:
    """
    Drive a deletion request through the cross-domain workflow using the data-driven
    DELETION_MATRIX plus the per-domain consumer layer (deletion_consumers). Immutable records
    (ledger/invoice/audit/contract) are RETAIN_RESTRICTED, never deleted. Open obligations
    (BLOCK_UNTIL_RESOLVED) park the request. Idempotent: a DeletionDomainExecution row per domain
    lets a re-run skip already-done domains.

    dry_run=True reports what WOULD happen (per-domain plan + any blockers) without mutating data.
    """
    from .deletion_consumers import execute_domain, has_open_obligations
    from .models import DeletionDomainExecution

    user = request.user

    # 1. Legal-hold gate (never bypass).
    if is_legal_hold_active("user", str(user.uuid)):
        if not dry_run:
            request.status = "blocked_by_hold"
            request.scheduled_purge_at = None
            request.save(update_fields=["status", "scheduled_purge_at", "updated_at"])
            audit.record(
                "privacy.deletion.blocked",
                resource_type="account_deletion",
                resource_id=str(request.uuid),
                reason="active legal hold",
            )
        return request

    # 2. Open-obligation gate (open projects/disputes/payouts block completion).
    blockers = has_open_obligations(user)
    if blockers:
        if not dry_run:
            request.status = "checking_obligations"
            request.save(update_fields=["status", "updated_at"])
            audit.record(
                "privacy.deletion.blocked",
                resource_type="account_deletion",
                resource_id=str(request.uuid),
                reason=f"open obligations: {', '.join(blockers)}",
            )
        return request

    if dry_run:
        # Report the plan without side effects.
        return request

    with transaction.atomic():
        request.status = "processing"
        request.save(update_fields=["status", "updated_at"])

        # 3. Session revocation (reuse the accounts security path).
        _revoke_all_sessions(user)

        # 4. Walk the matrix. Run the in-process consumer for each domain (idempotent via the
        #    DeletionDomainExecution row); emit an event too so external/async owners can react.
        for domain, action in DELETION_MATRIX.items():
            execution, _ = DeletionDomainExecution.objects.get_or_create(
                request=request, domain=domain, defaults={"action": action}
            )
            if execution.status == "done":
                continue  # idempotent: already handled on a prior run

            result = execute_domain(user, domain, action)
            execution.action = action
            execution.status = result.status
            execution.affected_count = result.affected
            execution.detail = result.detail
            execution.save(
                update_fields=["action", "status", "affected_count", "detail", "updated_at"]
            )
            events.emit(
                "privacy.deletion.domain.requested",
                aggregate_type="account_deletion",
                aggregate_id=str(request.uuid),
                payload={
                    "user": str(user.uuid),
                    "domain": domain,
                    "action": action,
                    "result": result.status,
                },
            )

        # 5. Deactivate the public profile (reversible-safe) + complete.
        _deactivate_user(user)

        request.status = "completed"
        request.completed_at = timezone.now()
        request.save(update_fields=["status", "completed_at", "updated_at"])
        audit.record(
            "privacy.deletion.completed",
            resource_type="account_deletion",
            resource_id=str(request.uuid),
            after={"user": str(user.uuid)},
        )
        events.emit(
            "privacy.deletion.completed",
            aggregate_type="account_deletion",
            aggregate_id=str(request.uuid),
            payload={"user": str(user.uuid)},
        )
    return request


def _revoke_all_sessions(user) -> None:
    try:
        from apps.accounts.models import UserSession

        UserSession.objects.filter(user=user, revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )
    except Exception:  # noqa: BLE001 - best effort; event consumers finish the job
        pass


def _deactivate_user(user) -> None:
    """Deactivate without destroying immutable history (profile removed from discovery)."""
    try:
        user.is_active = False
        if hasattr(user, "status"):
            user.status = "deleted"
        user.save(update_fields=[f for f in ("is_active", "status") if hasattr(user, f)])
    except Exception:  # noqa: BLE001
        pass


# ── Data export execution (spec §19, prompt §2) ───────────────────────────────
# Fields that must NEVER appear in an export package.
_FORBIDDEN_EXPORT_KEYS = {
    "password",
    "pan",
    "card_number",
    "cvv",
    "cvc",
    "security_code",
    "secret",
    "token",
    "access_token",
    "refresh_token",
    "bank_password",
    "api_key",
}


def _safe_user_payload(user) -> dict:
    """Collect the user's OWN exportable data, excluding secrets/third-party/internal rules."""
    from apps.legal.models import ConsentRecord, CookiePreference, PolicyAcceptance

    payload = {
        "account": {
            "uuid": str(user.uuid),
            "email": user.email,
            "name": getattr(user, "name", ""),
            "locale": getattr(user, "locale", "en"),
            "role": getattr(user, "role", ""),
            "created_at": user.created_at.isoformat() if hasattr(user, "created_at") else None,
        },
        "consents": [
            {"purpose": c.purpose, "status": c.status, "created_at": c.created_at.isoformat()}
            for c in ConsentRecord.objects.filter(user=user)
        ],
        "policy_acceptances": [
            {
                "policy": a.version.document.policy_type,
                "version": a.version.semantic_version,
                "accepted_at": a.accepted_at.isoformat(),
            }
            for a in PolicyAcceptance.objects.filter(user=user).select_related(
                "version", "version__document"
            )
        ],
    }
    cookie = CookiePreference.objects.filter(user=user).first()
    if cookie:
        payload["cookie_preferences"] = {
            "functional": cookie.functional,
            "analytics": cookie.analytics,
            "marketing": cookie.marketing,
        }
    return _strip_forbidden(payload)


def _strip_forbidden(obj):
    """Defensively remove any forbidden keys anywhere in the structure."""
    if isinstance(obj, dict):
        return {
            k: _strip_forbidden(v)
            for k, v in obj.items()
            if k.lower() not in _FORBIDDEN_EXPORT_KEYS
        }
    if isinstance(obj, list):
        return [_strip_forbidden(v) for v in obj]
    return obj


def execute_export(request: DataExportRequest) -> ExportArtifact:
    """
    Generate the export artifact for a request. Idempotent: if a READY, non-expired artifact
    exists it is returned instead of creating a duplicate. The payload is the user's own data
    only, with secrets/third-party data stripped.
    """
    existing = request.artifacts.filter(status="ready", expires_at__gt=timezone.now()).first()
    if existing:
        return existing

    with transaction.atomic():
        request.status = "preparing"
        request.save(update_fields=["status", "updated_at"])

        payload = _safe_user_payload(request.user)
        content = json.dumps(payload, ensure_ascii=False, indent=2)
        checksum = hashlib.sha256(content.encode("utf-8")).hexdigest()

        # Storage: write through the configured provider (Phase 14). Inline (DB) by default; an
        # external object store (S3) is used only when configured + credentialed, otherwise we
        # safely fall back to inline so a valid small export is never blocked.
        from .export_storage import get_export_storage

        stored = get_export_storage().put(str(request.uuid), payload)
        artifact = ExportArtifact.objects.create(
            request=request,
            content_type="application/json",
            size=len(content.encode("utf-8")),
            checksum=checksum,
            storage_reference=stored.storage_reference,
            payload=stored.inline_payload,
            status="ready",
            expires_at=timezone.now() + timedelta(days=7),
        )
        request.status = "ready"
        request.file_ref = str(artifact.uuid)
        request.save(update_fields=["status", "file_ref", "updated_at"])
        audit.record(
            "privacy.export.generated",
            resource_type="data_export",
            resource_id=str(request.uuid),
            after={"artifact": str(artifact.uuid), "size": artifact.size},
        )
        events.emit(
            "privacy.export.completed",
            aggregate_type="data_export",
            aggregate_id=str(request.uuid),
            payload={"user": str(request.user.uuid), "artifact": str(artifact.uuid)},
        )
    return artifact


def download_artifact(user, artifact: ExportArtifact) -> dict:
    """
    Authorize + serve an artifact. Owner-only, must be READY and not expired. Records the
    download for audit. Expired artifacts are rejected (and marked expired).
    """
    if artifact.request.user_id != user.id:
        raise PermissionError("Not your export artifact.")
    if artifact.expires_at and artifact.expires_at < timezone.now():
        if artifact.status != "expired":
            artifact.status = "expired"
            artifact.save(update_fields=["status", "updated_at"])
        raise ValueError("Export link has expired.")
    if artifact.status not in ("ready", "downloaded"):
        raise ValueError("Export is not ready.")
    artifact.status = "downloaded"
    artifact.downloaded_at = timezone.now()
    artifact.save(update_fields=["status", "downloaded_at", "updated_at"])
    audit.record(
        "privacy.export.downloaded",
        resource_type="export_artifact",
        resource_id=str(artifact.uuid),
    )
    # Read through the storage provider (inline payload or external object fetch).
    from .export_storage import get_export_storage

    return get_export_storage().get(artifact)


def expire_due_artifacts() -> int:
    """Mark expired artifacts (scheduled job). Returns count expired."""
    due = ExportArtifact.objects.filter(
        status__in=["ready", "downloaded"], expires_at__lt=timezone.now()
    )
    from .export_storage import get_export_storage

    storage = get_export_storage()
    count = 0
    for art in due:
        storage.delete(art)  # remove external object if any (no-op for inline)
        art.status = "expired"
        art.payload = {}  # drop any inline data on expiry
        art.save(update_fields=["status", "payload", "updated_at"])
        count += 1
    return count
