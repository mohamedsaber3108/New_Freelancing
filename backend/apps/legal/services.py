"""
Legal / privacy / consent domain services — the authoritative business logic.

Views stay thin; this module owns the rules, writes audit records, and emits domain events
through the house outbox. The BACKEND is the source of truth: the frontend consent store is a
cache that syncs here.
"""

from __future__ import annotations

import hashlib
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.core import audit, events

from .models import (
    AccountDeletionRequest,
    ConsentPurpose,
    ConsentRecord,
    ConsentStatus,
    CookiePreference,
    DataExportRequest,
    JurisdictionRuleSet,
    LegalEntityConfig,
    LegalHold,
    MarketingPreference,
    PolicyAcceptance,
    PolicyDocument,
    PolicyLifecycle,
    PolicyVersion,
    PrivacyRequest,
    PrivacyRequestStatus,
    PrivacyRequestType,
)


def content_hash(title: str, body: str) -> str:
    return hashlib.sha256(f"{title}\n\n{body}".encode("utf-8")).hexdigest()


# ── Legal entity configuration (Phase 9) ─────────────────────────────────────
def get_legal_entity_config() -> LegalEntityConfig:
    """
    Return the singleton LegalEntityConfig, creating an empty (unconfigured) row if none exists.
    Values are never fabricated; an unconfigured row simply reports all required fields missing.
    """
    config = LegalEntityConfig.objects.order_by("created_at").first()
    if config is None:
        config = LegalEntityConfig.objects.create()
    return config


def legal_config_status() -> dict:
    """Report whether legal identity is complete and, if not, exactly what is missing."""
    config = get_legal_entity_config()
    missing = config.missing_required_fields()
    return {
        "is_published": config.is_published,
        "is_config_complete": not missing,
        "missing_required_fields": missing,
    }


def can_publish_final_legal_content() -> bool:
    """
    Publication gate: legal content may only be presented as FINAL when the legal entity config
    is complete AND explicitly marked published. Otherwise pages keep their review/draft banner.
    """
    config = get_legal_entity_config()
    return config.is_published and config.is_config_complete()


# ── Policy versioning ────────────────────────────────────────────────────────
def publish_policy_version(version: PolicyVersion, *, approved_by: str = "") -> PolicyVersion:
    """
    Publish a draft/approved version immutably. Supersedes the previous published version of the
    same (document, jurisdiction, locale). Published versions must never be edited in place.
    """
    if version.status == PolicyLifecycle.PUBLISHED:
        return version
    with transaction.atomic():
        previous = (
            PolicyVersion.objects.filter(
                document=version.document,
                jurisdiction=version.jurisdiction,
                locale=version.locale,
                status=PolicyLifecycle.PUBLISHED,
            )
            .order_by("-published_at")
            .first()
        )
        if previous:
            previous.status = PolicyLifecycle.SUPERSEDED
            previous.save(update_fields=["status", "updated_at"])
            version.supersedes = previous

        version.content_hash = content_hash(version.title, version.body)
        version.status = PolicyLifecycle.PUBLISHED
        version.published_at = timezone.now()
        if version.effective_at is None:
            version.effective_at = version.published_at
        if approved_by:
            version.approved_by = approved_by
        version.save()

        audit.record(
            "legal.policy.published",
            resource_type="policy_version",
            resource_id=str(version.uuid),
            after={
                "type": version.document.policy_type,
                "version": version.semantic_version,
                "material": version.material_change,
            },
        )
        events.emit(
            "legal.policy.published",
            aggregate_type="policy_version",
            aggregate_id=str(version.uuid),
            payload={
                "policy_type": version.document.policy_type,
                "semantic_version": version.semantic_version,
                "material_change": version.material_change,
                "reacceptance_required": version.reacceptance_required,
            },
        )
    return version


# ── Policy acceptance ────────────────────────────────────────────────────────
def record_acceptance(
    user,
    version: PolicyVersion,
    *,
    method: str = "signup",
    locale: str = "en",
    acceptance_type: str = "accept",
    jurisdiction: str = "",
    evidence_ref: str = "",
) -> PolicyAcceptance:
    """Store an authoritative acceptance (idempotent per user+version)."""
    with transaction.atomic():
        acceptance, created = PolicyAcceptance.objects.get_or_create(
            user=user,
            version=version,
            defaults={
                "acceptance_type": acceptance_type,
                "method": method,
                "locale": locale,
                "jurisdiction": jurisdiction,
                "evidence_ref": evidence_ref,
            },
        )
        if created:
            audit.record(
                "legal.policy.accepted",
                resource_type="policy_version",
                resource_id=str(version.uuid),
                after={"user": str(user.uuid), "type": version.document.policy_type},
            )
            events.emit(
                "legal.policy.accepted",
                aggregate_type="policy_acceptance",
                aggregate_id=str(acceptance.uuid),
                payload={
                    "user": str(user.uuid),
                    "policy_type": version.document.policy_type,
                    "semantic_version": version.semantic_version,
                },
            )
    return acceptance


def accept_current(user, policy_type: str, **kwargs) -> PolicyAcceptance | None:
    """Accept the current published version of a policy type."""
    doc = PolicyDocument.objects.filter(policy_type=policy_type).first()
    if not doc:
        return None
    version = doc.current_version()
    if not version:
        return None
    return record_acceptance(user, version, **kwargs)


# ── Consent ──────────────────────────────────────────────────────────────────
def set_consent(
    user,
    purpose: str,
    granted: bool,
    *,
    method: str = "settings",
    jurisdiction: str = "",
    rule_version: str = "",
    consent_version: str = "",
    ui_surface: str = "",
    locale: str = "en",
) -> ConsentRecord:
    """Grant or deny a single consent purpose. One record per (user, purpose)."""
    now = timezone.now()
    with transaction.atomic():
        record, _ = ConsentRecord.objects.get_or_create(user=user, purpose=purpose)
        record.status = ConsentStatus.GRANTED if granted else ConsentStatus.DENIED
        record.method = method
        record.jurisdiction = jurisdiction
        record.jurisdiction_rule_version = rule_version
        record.consent_version = consent_version
        record.ui_surface = ui_surface
        record.locale = locale
        if granted:
            record.granted_at = now
        else:
            record.denied_at = now
        record.save()
        audit.record(
            "legal.consent.granted" if granted else "legal.consent.denied",
            resource_type="consent",
            resource_id=purpose,
            after={"user": str(user.uuid), "status": record.status},
        )
        events.emit(
            "legal.consent.granted" if granted else "legal.consent.denied",
            aggregate_type="consent_record",
            aggregate_id=str(record.uuid),
            payload={"user": str(user.uuid), "purpose": purpose, "status": record.status},
        )
    return record


def withdraw_consent(user, purpose: str) -> ConsentRecord | None:
    """Withdraw a previously-granted consent; future processing for the purpose must stop."""
    record = ConsentRecord.objects.filter(user=user, purpose=purpose).first()
    if not record:
        return None
    with transaction.atomic():
        record.status = ConsentStatus.WITHDRAWN
        record.withdrawn_at = timezone.now()
        record.save(update_fields=["status", "withdrawn_at", "updated_at"])
        audit.record(
            "legal.consent.withdrawn",
            resource_type="consent",
            resource_id=purpose,
            after={"user": str(user.uuid)},
        )
        events.emit(
            "legal.consent.withdrawn",
            aggregate_type="consent_record",
            aggregate_id=str(record.uuid),
            payload={"user": str(user.uuid), "purpose": purpose},
        )
    return record


# ── Cookie preferences ───────────────────────────────────────────────────────
def save_cookie_preferences(
    user,
    *,
    functional: bool,
    analytics: bool,
    marketing: bool,
    consent_version: str = "",
    rule_version: str = "",
) -> CookiePreference:
    """Persist authenticated cookie preferences + mirror each category into a ConsentRecord."""
    with transaction.atomic():
        pref, _ = CookiePreference.objects.get_or_create(user=user)
        pref.functional = functional
        pref.analytics = analytics
        pref.marketing = marketing
        pref.consent_version = consent_version
        pref.jurisdiction_rule_version = rule_version
        pref.decided_at = timezone.now()
        pref.save()
        # Keep per-category consent records in lockstep (purpose-level evidence).
        set_consent(
            user,
            ConsentPurpose.COOKIE_FUNCTIONAL,
            functional,
            method="banner",
            consent_version=consent_version,
        )
        set_consent(
            user,
            ConsentPurpose.COOKIE_ANALYTICS,
            analytics,
            method="banner",
            consent_version=consent_version,
        )
        set_consent(
            user,
            ConsentPurpose.COOKIE_MARKETING,
            marketing,
            method="banner",
            consent_version=consent_version,
        )
        audit.record(
            "legal.cookies.updated",
            resource_type="cookie_preference",
            resource_id=str(user.uuid),
            after={"functional": functional, "analytics": analytics, "marketing": marketing},
        )
    return pref


# ── Marketing preferences ────────────────────────────────────────────────────
def save_marketing_preferences(
    user,
    *,
    email: bool,
    sms: bool,
    push: bool,
    partner: bool = False,
    whatsapp: bool | None = None,
    source: str = "settings",
) -> MarketingPreference:
    """Persist marketing opt-ins. Any withdrawal sets a hard suppression flag. `whatsapp=None`
    leaves the WhatsApp choice as it was, so callers that predate it do not change it."""
    with transaction.atomic():
        pref, _ = MarketingPreference.objects.get_or_create(user=user)
        if whatsapp is None:
            whatsapp = pref.whatsapp
        any_withdrawn = (
            (pref.email and not email)
            or (pref.sms and not sms)
            or (pref.push and not push)
            or (pref.whatsapp and not whatsapp)
        )
        wa_changed = whatsapp != pref.whatsapp
        pref.email = email
        pref.sms = sms
        pref.push = push
        pref.partner = partner
        pref.whatsapp = whatsapp
        if any_withdrawn and not (email or sms or push or partner or whatsapp):
            pref.suppressed = True
            pref.suppressed_at = timezone.now()
        elif email or sms or push or partner or whatsapp:
            pref.suppressed = False
            pref.suppressed_at = None
        pref.updated_source = source
        pref.save()
        set_consent(user, ConsentPurpose.MARKETING_EMAIL, email, method=source)
        set_consent(user, ConsentPurpose.MARKETING_SMS, sms, method=source)
        set_consent(user, ConsentPurpose.MARKETING_PUSH, push, method=source)
        if wa_changed:
            set_consent(user, ConsentPurpose.MARKETING_WHATSAPP, whatsapp, method=source)
        audit.record(
            "legal.marketing.updated",
            resource_type="marketing_preference",
            resource_id=str(user.uuid),
            after={
                "email": email,
                "sms": sms,
                "push": push,
                "whatsapp": whatsapp,
                "suppressed": pref.suppressed,
            },
        )
    return pref


# ── Jurisdiction helpers ─────────────────────────────────────────────────────
def active_rule_set(jurisdiction_code: str) -> JurisdictionRuleSet | None:
    return (
        JurisdictionRuleSet.objects.filter(jurisdiction__code=jurisdiction_code, is_active=True)
        .order_by("-created_at")
        .first()
    )


def privacy_deadline_for(jurisdiction_code: str) -> int | None:
    """Return the configured privacy-request deadline (days) or None if unconfigured."""
    rs = active_rule_set(jurisdiction_code)
    if not rs or rs.privacy_request_deadline_days <= 0:
        return None
    return rs.privacy_request_deadline_days


# ── Privacy requests ─────────────────────────────────────────────────────────
def create_privacy_request(
    user,
    request_type: str,
    *,
    jurisdiction: str = "",
    detail: str = "",
) -> PrivacyRequest:
    """Create a data-subject rights request with a jurisdiction-derived deadline where known."""
    with transaction.atomic():
        due_at = None
        days = privacy_deadline_for(jurisdiction) if jurisdiction else None
        if days:
            due_at = timezone.now() + timedelta(days=days)

        # Honor active legal holds on this user (deletion/restriction cannot proceed blindly).
        hold = LegalHold.objects.filter(
            scope_type="user", scope_id=str(user.uuid), status="active"
        ).exists()

        req = PrivacyRequest.objects.create(
            user=user,
            request_type=request_type,
            jurisdiction=jurisdiction,
            detail=detail,
            due_at=due_at,
            legal_hold_applied=hold,
        )
        audit.record(
            "privacy.request.created",
            resource_type="privacy_request",
            resource_id=str(req.uuid),
            after={"type": request_type, "jurisdiction": jurisdiction, "hold": hold},
        )
        events.emit(
            "privacy.request.created",
            aggregate_type="privacy_request",
            aggregate_id=str(req.uuid),
            payload={"user": str(user.uuid), "type": request_type},
        )
    return req


def request_data_export(user) -> DataExportRequest:
    with transaction.atomic():
        exp = DataExportRequest.objects.create(
            user=user, status="requested", expires_at=timezone.now() + timedelta(days=7)
        )
        audit.record(
            "privacy.export.requested",
            resource_type="data_export",
            resource_id=str(exp.uuid),
        )
        events.emit(
            "privacy.export.requested",
            aggregate_type="data_export",
            aggregate_id=str(exp.uuid),
            payload={"user": str(user.uuid)},
        )
    return exp


def request_account_deletion(user, *, reason: str = "") -> AccountDeletionRequest:
    """
    Create a deletion WORKFLOW record. If an active legal hold exists, it is blocked rather than
    proceeding. Actual erasure/anonymization is a separate (BLOCKED) background job.
    """
    with transaction.atomic():
        hold = LegalHold.objects.filter(
            scope_type="user", scope_id=str(user.uuid), status="active"
        ).exists()
        req = AccountDeletionRequest.objects.create(
            user=user,
            reason=reason,
            status="blocked_by_hold" if hold else "grace_period",
            scheduled_purge_at=(None if hold else timezone.now() + timedelta(days=14)),
        )
        audit.record(
            "privacy.deletion.requested",
            resource_type="account_deletion",
            resource_id=str(req.uuid),
            after={"blocked_by_hold": hold},
        )
        events.emit(
            "privacy.deletion.requested",
            aggregate_type="account_deletion",
            aggregate_id=str(req.uuid),
            payload={"user": str(user.uuid), "blocked_by_hold": hold},
        )
    return req


def cancel_account_deletion(user, request_uuid: str) -> AccountDeletionRequest | None:
    req = AccountDeletionRequest.objects.filter(user=user, uuid=request_uuid).first()
    if not req or req.status in ("completed", "cancelled"):
        return req
    req.status = "cancelled"
    req.cancelled_at = timezone.now()
    req.save(update_fields=["status", "cancelled_at", "updated_at"])
    audit.record(
        "privacy.deletion.cancelled",
        resource_type="account_deletion",
        resource_id=str(req.uuid),
    )
    return req


# Convenience mapping used by the marketing-opt-out privacy request type.
PRIVACY_REQUEST_TYPES = set(PrivacyRequestType.values)
PRIVACY_REQUEST_STATUSES = set(PrivacyRequestStatus.values)


# ── Privacy-request operator transitions (Phase 15) ──────────────────────────
# Allowed state machine for an operator advancing a privacy request. Terminal states accept no
# further transitions. Validated server-side so an operator cannot skip required steps.
PRIVACY_REQUEST_TRANSITIONS: dict[str, set[str]] = {
    PrivacyRequestStatus.SUBMITTED: {
        PrivacyRequestStatus.IDENTITY_CHECK,
        PrivacyRequestStatus.IN_REVIEW,
        PrivacyRequestStatus.CANCELLED,
    },
    PrivacyRequestStatus.IDENTITY_CHECK: {
        PrivacyRequestStatus.IN_REVIEW,
        PrivacyRequestStatus.DENIED_WITH_REASON,
        PrivacyRequestStatus.CANCELLED,
    },
    PrivacyRequestStatus.IN_REVIEW: {
        PrivacyRequestStatus.DATA_DISCOVERY,
        PrivacyRequestStatus.LEGAL_REVIEW,
        PrivacyRequestStatus.DENIED_WITH_REASON,
        PrivacyRequestStatus.CANCELLED,
    },
    PrivacyRequestStatus.DATA_DISCOVERY: {
        PrivacyRequestStatus.LEGAL_REVIEW,
        PrivacyRequestStatus.FULFILLMENT,
    },
    PrivacyRequestStatus.LEGAL_REVIEW: {
        PrivacyRequestStatus.FULFILLMENT,
        PrivacyRequestStatus.DENIED_WITH_REASON,
    },
    PrivacyRequestStatus.FULFILLMENT: {
        PrivacyRequestStatus.COMPLETED,
        PrivacyRequestStatus.PARTIALLY_FULFILLED,
    },
    # Terminal states: no onward transitions.
    PrivacyRequestStatus.COMPLETED: set(),
    PrivacyRequestStatus.PARTIALLY_FULFILLED: set(),
    PrivacyRequestStatus.DENIED_WITH_REASON: set(),
    PrivacyRequestStatus.CANCELLED: set(),
}


def transition_privacy_request(
    request: PrivacyRequest, to_status: str, *, actor: str = "", note: str = ""
) -> PrivacyRequest:
    """
    Operator-driven state transition for a privacy request, validated against the allowed state
    machine. Raises ValueError on an illegal transition. Writes an audit record; never silently
    jumps states. Deletion/erasure fulfilment itself still runs through the deletion orchestration
    (never a blind delete here).
    """
    current = request.status
    allowed = PRIVACY_REQUEST_TRANSITIONS.get(current, set())
    if to_status not in PRIVACY_REQUEST_STATUSES:
        raise ValueError(f"Unknown status '{to_status}'.")
    if to_status not in allowed:
        raise ValueError(f"Illegal transition {current} → {to_status}.")

    with transaction.atomic():
        request.status = to_status
        if to_status == PrivacyRequestStatus.IDENTITY_CHECK:
            request.identity_verified = request.identity_verified
        request.save(update_fields=["status", "updated_at"])
        audit.record(
            "privacy.request.transitioned",
            resource_type="privacy_request",
            resource_id=str(request.uuid),
            before={"status": current},
            after={"status": to_status},
            reason=note or f"operator:{actor}",
        )
        events.emit(
            "privacy.request.transitioned",
            aggregate_type="privacy_request",
            aggregate_id=str(request.uuid),
            payload={"from": current, "to": to_status, "actor": actor},
        )
    return request
