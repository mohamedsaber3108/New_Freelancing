"""
Chat message rules (Spec 07): post, edit, soft delete, read receipts, missed-event sync.

Views and the WebSocket consumer call these functions; neither holds message logic. Every
change emits an outbox event in the same transaction, and the `realtime.push` engine turns the
event into a WebSocket push (apps/realtime/engines.py).
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Max, Q
from django.utils import timezone
from django.utils.html import strip_tags

from apps.core import flags
from apps.core.events import emit

from . import projections as pj
from .models import Conversation, Message

MAX_BODY = 5000
MAX_ATTACHMENTS = 10
MISSED_LIMIT = 200
_CONTROL = {c: None for c in range(32) if c not in (9, 10)}


class MessageError(Exception):
    def __init__(self, message: str, status: int = 400, field: str = "body"):
        super().__init__(message)
        self.message, self.status, self.field = message, status, field


def clean_body(body: str) -> str:
    """Plain text only: tags and control characters are removed, edges trimmed."""
    return strip_tags(body).translate(_CONTROL).strip()


def has_contract(c: Conversation) -> bool:
    """True when masking must not apply: staff or support are present, a single member talks to
    themself, or a project with a contract or order links two members as client and provider.

    shortcut: only individual providers (`owner_user`) are matched. A provider owned by an
    organisation keeps masking on until Spec 08 gives contracts a user-level party list.
    """
    from apps.engagement.models import Project

    members = list(c.members.values_list("pk", "is_staff"))
    if len(members) < 2 or any(is_staff for _pk, is_staff in members):
        return True
    ids = [pk for pk, _ in members]
    return (
        Project.objects.filter(
            Q(contract__isnull=False) | Q(order__isnull=False),
            client_user_id__in=ids,
            provider__owner_user_id__in=ids,
        )
        .exclude(client_user_id=F("provider__owner_user_id"))
        .exists()
    )


def _mask(c: Conversation, body: str) -> tuple[str, list[dict]]:
    from apps.realtime.masking import mask_text

    return mask_text(body) if not has_contract(c) else (body, [])


def _record_fraud_signal(user, c: Conversation, findings: list[dict]) -> None:
    """One FraudSignal per masked message. No ban; staff review. No raw contact text is kept."""
    from apps.trust.models import FraudSignal

    since = timezone.now() - timedelta(hours=24)
    recent = FraudSignal.objects.filter(
        subject_type="user",
        subject_id=str(user.uuid),
        signal="contact_masked",
        created_at__gte=since,
    ).count()
    kinds = sorted({f["kind"] for f in findings})
    FraudSignal.objects.create(
        subject_type="user",
        subject_id=str(user.uuid),
        signal="contact_masked",
        severity="medium" if recent >= 2 else "low",
        detail=f"conversation {c.uuid}; kinds: {', '.join(kinds)}"[:500],
    )


def _member_ids(c: Conversation) -> list[str]:
    return [str(u) for u in c.members.values_list("uuid", flat=True)]


def _event(kind: str, c: Conversation, m: Message, **extra) -> None:
    emit(
        kind,
        "conversation",
        str(c.uuid),
        {
            "conversation_id": str(c.uuid),
            "message": pj.message(m),
            "sender_id": str(m.sender.uuid) if m.sender_id else "",
            "member_ids": _member_ids(c),
            **extra,
        },
    )


def _attach_files(user, c: Conversation, ids: list) -> list[dict]:
    from apps.files.models import FileScope, ScanStatus, StoredFile, UploadStatus
    from apps.files.services import file_dict

    if not ids:
        return []
    if not isinstance(ids, list) or len(ids) > MAX_ATTACHMENTS:
        raise MessageError(f"Attach up to {MAX_ATTACHMENTS} files.", field="attachments")
    files = list(
        StoredFile.objects.filter(
            uuid__in=[str(i) for i in ids],
            owner=user,
            scope=FileScope.MESSAGE,
            context_id=str(c.uuid),
            status=UploadStatus.READY,
        ).exclude(scan_status=ScanStatus.BLOCKED)
    )
    if len(files) != len(set(str(i) for i in ids)):
        raise MessageError("One of the files cannot be attached.", field="attachments")
    return [file_dict(f) for f in files]


def post(c: Conversation, user, body: str, *, reply_to=None, attachments=None) -> dict:
    """Append one message. Caller must have checked that `user` is a member."""
    body = clean_body(body)
    files = _attach_files(user, c, attachments or [])
    if not body and not files:
        raise MessageError("Write 1 to 5000 characters.")
    with transaction.atomic():
        # Lock the conversation so seq numbers are gapless and two first posts cannot both
        # copy the JSON history.
        c = Conversation.objects.select_for_update().get(pk=c.pk)
        pj._copy_json_history(c)  # history first, so it keeps its place before the new row
        parent = None
        if reply_to:
            parent = c.rows.filter(uuid=str(reply_to), deleted_at__isnull=True).first()
            if parent is None:
                raise MessageError("The message you reply to was not found.", 404, "replyTo")
        masked, findings = _mask(c, body)
        seq = (c.rows.aggregate(m=Max("seq"))["m"] or 0) + 1
        payload = {"files": files} if files else {}
        if findings:
            payload["masked"] = sorted({f["kind"] for f in findings})
        m = Message.objects.create(
            conversation=c,
            sender=user,
            author=(user.get_full_name() or "").strip() or "Member",  # never the email
            author_role=user.role,
            body=masked,
            kind="file" if files and not masked else "text",
            payload=payload,
            reply_to=parent,
            seq=seq,
        )
        preview = masked or (files[0]["name"] if files else "")
        Conversation.objects.filter(pk=c.pk).update(
            last_message=preview[:1000], last_at=m.created_at
        )
        if findings:
            _record_fraud_signal(user, c, findings)
        _event("message.created", c, m)
        if flags.is_on("realtime.message_notifications"):
            _notify_members(c, user, preview)
    out = pj.message(m, user)
    if findings:
        out["maskedNotice"] = "contact_masked"  # the UI maps this code to its en/ar text
    return out


def _notify_members(c: Conversation, sender, preview: str) -> None:
    from .notify import notify

    for member in c.members.exclude(pk=sender.pk):
        notify(
            member,
            "message.new",
            str(c.uuid),
            {"title": c.title, "body": preview[:200], "category": "messages"},
        )


def _own_message(c: Conversation, user, message_uuid) -> Message:
    m = c.rows.select_related("sender", "reply_to").filter(uuid=str(message_uuid)).first()
    if m is None or m.sender_id != user.pk or m.deleted_at is not None:
        raise MessageError("Message not found.", 404, "message")
    return m


def edit(c: Conversation, user, message_uuid, body: str) -> dict:
    body = clean_body(body)
    if not body:
        raise MessageError("Write 1 to 5000 characters.")
    with transaction.atomic():
        m = _own_message(c, user, message_uuid)
        if m.legacy is not None or m.kind not in ("text", "file"):
            raise MessageError("This message cannot be edited.", 409, "message")
        if timezone.now() - m.created_at > timedelta(minutes=settings.MESSAGE_EDIT_WINDOW_MIN):
            raise MessageError(
                f"Messages can be edited for {settings.MESSAGE_EDIT_WINDOW_MIN} minutes.", 409
            )
        masked, findings = _mask(c, body)
        m.body = masked
        m.edited_at = timezone.now()
        if findings:
            m.payload = {**m.payload, "masked": sorted({f["kind"] for f in findings})}
            _record_fraud_signal(user, c, findings)
        m.save(update_fields=["body", "edited_at", "payload", "updated_at"])
        _event("message.updated", c, m)
    out = pj.message(m, user)
    if findings:
        out["maskedNotice"] = "contact_masked"
    return out


def delete(c: Conversation, user, message_uuid) -> dict:
    with transaction.atomic():
        m = _own_message(c, user, message_uuid)
        m.deleted_at = timezone.now()
        m.save(update_fields=["deleted_at", "updated_at"])
        _event("message.deleted", c, m)
    return pj.message(m, user)


def mark_read(c: Conversation, user, message_uuid) -> int:
    """Mark messages from other people, up to and including `message_uuid`, as read."""
    target = c.rows.filter(uuid=str(message_uuid)).first()
    if target is None:
        raise MessageError("Message not found.", 404, "message")
    with transaction.atomic():
        now = timezone.now()
        n = (
            c.rows.filter(read_at__isnull=True, id__lte=target.id)
            .exclude(sender=user)
            .filter(legacy__isnull=True)
            .update(read_at=now)
        )
        if n:
            emit(
                "message.read",
                "conversation",
                str(c.uuid),
                {
                    "conversation_id": str(c.uuid),
                    "reader_id": str(user.uuid),
                    "up_to_seq": target.seq,
                    "at": now.isoformat(),
                    "member_ids": _member_ids(c),
                },
            )
    return n


def missed(c: Conversation, user, after_seq: int, since=None) -> dict:
    """What a reconnecting client missed: new messages after `after_seq`, and older ones that
    were edited, deleted or read since `since`."""
    new = list(
        c.rows.select_related("sender", "reply_to")
        .filter(seq__gt=after_seq)
        .order_by("seq")[: MISSED_LIMIT + 1]
    )
    more = len(new) > MISSED_LIMIT
    new = new[:MISSED_LIMIT]
    updated = []
    if since is not None:
        updated = list(
            c.rows.select_related("sender", "reply_to").filter(
                seq__lte=after_seq, updated_at__gt=since, legacy__isnull=True
            )[:MISSED_LIMIT]
        )
    return {
        "messages": [pj.message(m, user) for m in new],
        "updated": [pj.message(m, user) for m in updated],
        "lastSeq": new[-1].seq if new else after_seq,
        "hasMore": more,
        "serverTime": timezone.now().isoformat(),
    }


def unread_counts(user) -> dict:
    from .models import PlatformNotification

    messages = (
        Message.objects.filter(
            conversation__members=user,
            conversation__archived=False,
            read_at__isnull=True,
            legacy__isnull=True,
            deleted_at__isnull=True,
        )
        .exclude(sender=user)
        .count()
    )
    notes = PlatformNotification.objects.filter(user=user, read=False, archived=False).count()
    return {"messages": messages, "notifications": notes}
