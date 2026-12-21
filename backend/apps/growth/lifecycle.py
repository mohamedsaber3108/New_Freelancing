"""
Lifecycle messaging rules engine (Spec 15, requirement 5).

A rule says: when `trigger` has been true for `delay_hours`, write one message on `channel`.
Safety properties, each covered by a test:
* a rule that staff have not enabled produces nothing;
* a rule is capped per user (`max_per_user`) and a user is capped across rules per week;
* email needs the user's marketing opt-in and no suppression (unsubscribe = withdraw the opt-in);
* AI-written rules only ever create drafts, and staff approve each draft before it is queued;
* In-app messages go through the platform notification layer (`PlatformNotification`). E-mail goes
  through the same layer's sender (`notify.send_marketing_email`): suppression list, signed
  unsubscribe link and List-Unsubscribe headers included. The unsubscribe link withdraws the
  marketing e-mail opt-in. The opt-in is checked again at the moment of sending. A provider
  failure leaves the message `queued`; the next scan sends it.
* WhatsApp (apps.platform.whatsapp.send_marketing): only with LIFECYCLE_WHATSAPP_ENABLED (off by
  default) and WHATSAPP_ENABLED, for a user who opted in to WhatsApp marketing (not suppressed)
  and saved a valid number, using the rule's Meta-approved template. The opt-in is checked again
  when sending. A transient failure leaves the message queued; a refusal cancels it.
  BLOCKED-OWNER: a WhatsApp Business account and approved marketing templates; nothing here was
  run against Meta (the tests mock the HTTP call).
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import audit

from .models import (
    ContentSource,
    LifecycleChannel,
    LifecycleMessage,
    LifecycleRule,
    LifecycleTrigger,
    MessageStatus,
)

logger = logging.getLogger(__name__)
User = get_user_model()


# ── Triggers: yield (user, subject_ref) pairs that have been true for at least `cutoff` ────────
def _profile_incomplete(cutoff):
    qs = User.objects.filter(
        is_active=True, is_deleted=False, onboarding_complete=False, date_joined__lte=cutoff
    )
    return [(u, "onboarding") for u in qs[: settings.LIFECYCLE_SCAN_BATCH]]


def _intake_abandoned(cutoff):
    from apps.engagement.models import ClientRequest

    qs = (
        ClientRequest.objects.filter(
            status="draft",
            owner_user__isnull=False,
            owner_user__is_active=True,
            owner_user__is_deleted=False,
            updated_at__lte=cutoff,
        )
        .select_related("owner_user")
        .order_by("created_at")
    )
    return [(r.owner_user, str(r.uuid)) for r in qs[: settings.LIFECYCLE_SCAN_BATCH]]


def _contract_unfunded(cutoff):
    from apps.engagement.models import ContractRecord

    qs = (
        ContractRecord.objects.filter(
            is_signed=True,
            owner_user__isnull=False,
            owner_user__is_active=True,
            owner_user__is_deleted=False,
            updated_at__lte=cutoff,
        )
        .exclude(projects__milestones__payment="funded")
        .exclude(projects__milestones__payment="released")
        .select_related("owner_user")
        .distinct()
        .order_by("created_at")
    )
    return [(c.owner_user, str(c.uuid)) for c in qs[: settings.LIFECYCLE_SCAN_BATCH]]


TRIGGERS = {
    LifecycleTrigger.PROFILE_INCOMPLETE: _profile_incomplete,
    LifecycleTrigger.INTAKE_ABANDONED: _intake_abandoned,
    LifecycleTrigger.CONTRACT_UNFUNDED: _contract_unfunded,
}


# ── Eligibility ──────────────────────────────────────────────────────────────
def _may_receive(user, rule: LifecycleRule) -> bool:
    if rule.channel == LifecycleChannel.WHATSAPP:
        from apps.platform import whatsapp

        return bool(
            settings.WHATSAPP_ENABLED
            and settings.LIFECYCLE_WHATSAPP_ENABLED
            and rule.whatsapp_template
            and whatsapp.marketing_consent(user)
            and whatsapp.valid_number(whatsapp._number_of(user))
        )
    if rule.channel != LifecycleChannel.EMAIL:
        return True
    from apps.legal.models import MarketingPreference

    pref = MarketingPreference.objects.filter(user=user).first()
    return bool(pref and pref.email and not pref.suppressed)


def _within_caps(user, rule: LifecycleRule, now) -> bool:
    mine = LifecycleMessage.objects.filter(user=user).exclude(status=MessageStatus.CANCELLED)
    if mine.filter(rule=rule).count() >= rule.max_per_user:
        return False
    return mine.filter(created_at__gte=now - timedelta(days=7)).count() < rule.weekly_cap


def _compose(rule: LifecycleRule, user) -> tuple[str, str, str]:
    ar = getattr(user, "locale", "en") == "ar" and rule.subject_ar and rule.body_ar
    return ("ar", rule.subject_ar, rule.body_ar) if ar else ("en", rule.subject_en, rule.body_en)


def _initial_status(rule: LifecycleRule) -> str:
    if rule.content_source == ContentSource.AI:
        return MessageStatus.DRAFT  # AI text is never released without a staff decision
    return MessageStatus.QUEUED


def _deliver(message: LifecycleMessage) -> None:
    """Hand a queued message to the notification layer: in-app row, or one e-mail."""
    if message.status != MessageStatus.QUEUED:
        return
    if message.channel == LifecycleChannel.IN_APP:
        from apps.platform.models import PlatformNotification

        PlatformNotification.objects.create(
            user=message.user, category="growth", title=message.subject, body=message.body
        )
    elif message.channel == LifecycleChannel.EMAIL:
        from apps.platform import notify

        # The opt-in is read again now: the user may have withdrawn it since the message was made.
        if not _may_receive(message.user, message.rule):
            message.status = MessageStatus.CANCELLED
            message.save(update_fields=["status", "updated_at"])
            return
        try:
            sent = notify.send_marketing_email(message.user, message.subject, message.body)
        except Exception:  # noqa: BLE001 - provider trouble: stay queued, the next scan retries
            logger.warning("lifecycle e-mail not sent message=%s", message.uuid, exc_info=True)
            return
        if not sent:  # no address, or the address is on the suppression list
            message.status = MessageStatus.CANCELLED
            message.save(update_fields=["status", "updated_at"])
            return
    elif message.channel == LifecycleChannel.WHATSAPP:
        from apps.platform import whatsapp

        if not _may_receive(message.user, message.rule):  # opt-in withdrawn, or switched off
            message.status = MessageStatus.CANCELLED
            message.save(update_fields=["status", "updated_at"])
            return
        try:
            state, detail = whatsapp.send_marketing(
                message.user, message.rule.whatsapp_template, message.body
            )
        except whatsapp.WhatsAppRetry:
            logger.warning("lifecycle whatsapp not sent, will retry message=%s", message.uuid)
            return
        if state != "sent":
            logger.info("lifecycle whatsapp %s message=%s: %s", state, message.uuid, detail)
            message.status = MessageStatus.CANCELLED
            message.save(update_fields=["status", "updated_at"])
            return
    else:
        return
    message.status = MessageStatus.DELIVERED
    message.save(update_fields=["status", "updated_at"])


def send_queued_email(limit: int | None = None) -> int:
    """Send e-mail and WhatsApp messages that are still queued (a first attempt failed, or staff
    approved a draft). Returns how many were delivered."""
    qs = (
        LifecycleMessage.objects.filter(
            channel__in=(LifecycleChannel.EMAIL, LifecycleChannel.WHATSAPP),
            status=MessageStatus.QUEUED,
        )
        .select_related("user", "rule")
        .order_by("created_at")
    )
    done = 0
    for message in qs[: limit or settings.LIFECYCLE_SCAN_BATCH]:
        _deliver(message)
        message.refresh_from_db()
        done += message.status == MessageStatus.DELIVERED
    return done


def scan(now=None) -> dict:
    """Run every enabled rule once. Returns counts per rule key."""
    now = now or timezone.now()
    report: dict[str, dict] = {}
    for rule in LifecycleRule.objects.filter(enabled=True):
        cutoff = now - timedelta(hours=rule.delay_hours)
        made = skipped = 0
        for user, ref in TRIGGERS[rule.trigger](cutoff):
            if not _may_receive(user, rule) or not _within_caps(user, rule, now):
                skipped += 1
                continue
            locale, subject, body = _compose(rule, user)
            try:
                with transaction.atomic():
                    message = LifecycleMessage.objects.create(
                        rule=rule,
                        user=user,
                        subject_ref=ref[:64],
                        channel=rule.channel,
                        locale=locale,
                        subject=subject,
                        body=body,
                        status=_initial_status(rule),
                    )
                    _deliver(message)
            except IntegrityError:
                skipped += 1  # same rule, user and subject already has a message
                continue
            made += 1
        report[rule.key] = {"created": made, "skipped": skipped}
    sent = send_queued_email()  # retries included
    if sent:
        report["_email_sent"] = sent
    return report


@transaction.atomic
def approve_draft(message: LifecycleMessage, staff_user, reason: str = "") -> LifecycleMessage:
    """Staff approval of a draft. Re-checks that the rule is still enabled and the user still
    qualifies for the channel; otherwise the draft is cancelled."""
    message = (
        LifecycleMessage.objects.select_for_update(of=("self",))
        .select_related("rule", "user")
        .get(pk=message.pk)
    )
    if message.status != MessageStatus.DRAFT:
        return message
    if not message.rule.enabled or not _may_receive(message.user, message.rule):
        message.status = MessageStatus.CANCELLED
    else:
        message.status = MessageStatus.QUEUED
        message.approved_by = staff_user
    message.save(update_fields=["status", "approved_by", "updated_at"])
    _deliver(message)
    audit.record(
        "growth.lifecycle.draft_approved",
        resource_type="lifecycle_message",
        resource_id=str(message.uuid),
        after={"status": message.status},
        reason=reason,
        actor=staff_user,
    )
    return message
