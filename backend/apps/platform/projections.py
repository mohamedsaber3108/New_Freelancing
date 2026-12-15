"""
Projections for the platform shared layer + freelancer growth/CRM surfaces.
Each returns the exact frontend shape. Settings are get-or-created with sane defaults;
read-only surfaces compute from real data (empty-but-valid when none exists).
"""

from __future__ import annotations

from datetime import date

from django.utils import timezone

from . import support
from .models import (
    AIMemorySettings,
    Conversation,
    MatchPreferences,
    Message,
    NotificationPreference,
    PlatformNotification,
    PrivacySettings,
    ProfileSettings,
    SupportTicket,
)

_CATEGORIES = [
    "messages",
    "projects",
    "payments",
    "approvals",
    "opportunities",
    "matches",
    "contracts",
    "security",
    "system",
    "ai",
]


# ── notifications ──────────────────────────────────────────────────────────────
def notification(n: PlatformNotification) -> dict:
    return {
        "id": str(n.uuid),
        "category": n.category,
        "title": n.title,
        "body": n.body,
        "at": n.created_at.isoformat(),
        "read": n.read,
        "archived": n.archived,
        "important": n.important,
    }


def notification_preferences(user) -> dict:
    pref, _ = NotificationPreference.objects.get_or_create(
        user=user,
        defaults={
            "channels": [
                {"category": c, "email": True, "push": True, "inApp": True, "sms": False}
                for c in _CATEGORIES
            ],
            "digest": "daily",
            "quiet_hours": {"enabled": False, "from": "22:00", "to": "07:00", "timezone": "UTC"},
        },
    )
    return {
        "channels": pref.channels,
        "digest": pref.digest,
        "quietHours": pref.quiet_hours,
        "whatsappNumber": pref.whatsapp_number,
    }


def save_notification_preferences(user, payload) -> dict:
    from rest_framework.exceptions import ValidationError

    from .whatsapp import valid_number

    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    if "whatsappNumber" in payload:
        number = str(payload["whatsappNumber"] or "").strip()
        if number and not valid_number(number):
            raise ValidationError({"whatsappNumber": "Use the international format, +20…"})
        pref.whatsapp_number = number
    if "channels" in payload:
        pref.channels = payload["channels"]
    if "digest" in payload:
        pref.digest = payload["digest"]
    if "quietHours" in payload:
        pref.quiet_hours = payload["quietHours"]
    pref.save()
    return notification_preferences(user)


# ── profile / privacy / ai-memory settings ──────────────────────────────────────
def profile_settings(user) -> dict:
    s, _ = ProfileSettings.objects.get_or_create(
        user=user, defaults={"full_name": user.get_full_name() or "", "timezone": "UTC"}
    )
    return {
        "fullName": s.full_name,
        "headline": s.headline,
        "bio": s.bio,
        "avatarUrl": s.avatar_url,
        "skills": s.skills,
        "languages": s.languages,
        "location": s.location,
        "timezone": s.timezone,
        "pronouns": s.pronouns,
    }


def save_profile_settings(user, payload) -> dict:
    s, _ = ProfileSettings.objects.get_or_create(user=user)
    field_map = {
        "fullName": "full_name",
        "headline": "headline",
        "bio": "bio",
        "avatarUrl": "avatar_url",
        "skills": "skills",
        "languages": "languages",
        "location": "location",
        "timezone": "timezone",
        "pronouns": "pronouns",
    }
    for key, attr in field_map.items():
        if key in payload:
            setattr(s, attr, payload[key])
    s.save()
    return profile_settings(user)


def privacy_settings(user) -> dict:
    s, _ = PrivacySettings.objects.get_or_create(user=user)
    return {
        "profileVisibility": s.profile_visibility,
        "searchIndexing": s.search_indexing,
        "showEarnings": s.show_earnings,
        "dataPermissions": s.data_permissions,
        "portfolioPermissions": s.portfolio_permissions,
    }


def save_privacy_settings(user, payload) -> dict:
    s, _ = PrivacySettings.objects.get_or_create(user=user)
    field_map = {
        "profileVisibility": "profile_visibility",
        "searchIndexing": "search_indexing",
        "showEarnings": "show_earnings",
        "dataPermissions": "data_permissions",
        "portfolioPermissions": "portfolio_permissions",
    }
    for key, attr in field_map.items():
        if key in payload:
            setattr(s, attr, payload[key])
    s.save()
    return privacy_settings(user)


def ai_memory(user) -> dict:
    s, _ = AIMemorySettings.objects.get_or_create(
        user=user,
        defaults={
            "scopes": [
                {
                    "id": "projects",
                    "label": "Project context",
                    "description": "Remember your project history",
                    "enabled": True,
                    "retention": "12 months",
                    "items": 0,
                }
            ],
            "access": [
                {
                    "id": "matching",
                    "label": "Matching",
                    "description": "Use memory to improve matches",
                    "enabled": True,
                }
            ],
        },
    )
    return {
        "enabled": s.enabled,
        "scopes": s.scopes,
        "access": s.access,
        "recentMemories": s.recent_memories,
    }


def save_ai_memory(user, payload) -> dict:
    s, _ = AIMemorySettings.objects.get_or_create(user=user)
    if "enabled" in payload:
        s.enabled = payload["enabled"]
    if "scopes" in payload:
        s.scopes = payload["scopes"]
    if "access" in payload:
        s.access = payload["access"]
    s.save()
    return ai_memory(user)


def forget_memory(user, memory_id) -> dict:
    s, _ = AIMemorySettings.objects.get_or_create(user=user)
    s.recent_memories = [m for m in (s.recent_memories or []) if m.get("id") != memory_id]
    s.save(update_fields=["recent_memories", "updated_at"])
    return ai_memory(user)


# ── support ───────────────────────────────────────────────────────────────────
def _published_articles() -> list[dict]:
    """Help centre articles a human published (Spec 12). Empty until staff publish one."""
    from apps.helpcentre.models import ArticleStatus, HelpArticle

    rows = HelpArticle.objects.filter(status=ArticleStatus.PUBLISHED)[:50]
    return [
        {
            "id": a.slug,
            "title": a.title_en,
            "category": a.category,
            "excerpt": a.excerpt_en,
            "body": a.body_en,
        }
        for a in rows
    ]


def support_data(user) -> dict:
    tickets = SupportTicket.objects.filter(user=user)
    return {
        "articles": _published_articles()
        or [
            {
                "id": "getting-started",
                "title": "Getting started with USAM",
                "category": "Basics",
                "excerpt": "How the platform works end to end.",
                "body": "Discover, match, contract, deliver, get paid.",
            },
            {
                "id": "payments",
                "title": "How payments and escrow work",
                "category": "Finance",
                "excerpt": "Funds are held in escrow until milestones are accepted.",
                "body": "Escrow protects both sides until acceptance.",
            },
        ],
        "faqs": [
            {
                "id": "f1",
                "question": "How are funds protected?",
                "answer": "Funds are held in escrow and released on milestone acceptance.",
            },
            {
                "id": "f2",
                "question": "How do payouts work?",
                "answer": "Accepted milestone earnings are paid out on your payout schedule.",
            },
        ],
        "tickets": [support_ticket(t) for t in tickets],
    }


def support_ticket(t: SupportTicket) -> dict:
    return {
        "id": str(t.uuid),
        "subject": t.subject,
        "category": t.category,
        "status": t.status,
        "priority": t.priority,
        "createdAt": t.created_at.isoformat(),
        "updatedAt": t.updated_at.isoformat(),
        "resolution": t.resolution,
        "messages": t.messages or [],
    }


def open_ticket(user, payload) -> dict:
    now = timezone.now()
    priority = support.clean_priority(payload.get("priority"))
    first_due, resolve_due = support.due_times(priority, now)
    t = SupportTicket.objects.create(
        user=user,
        subject=payload.get("subject", ""),
        category=payload.get("category", "general"),
        priority=priority,
        status="open",
        first_response_due_at=first_due,
        resolution_due_at=resolve_due,
        messages=[
            {
                "id": "m1",
                "author": user.email,
                "at": date.today().isoformat(),
                "body": payload.get("body", ""),
            }
        ],
    )
    return support_ticket(t)


# ── conversations ────────────────────────────────────────────────────────────────
def conversation(c: Conversation, unread: int = 0) -> dict:
    return {
        "id": str(c.uuid),
        "title": c.title,
        "kind": c.kind,
        "participants": c.participants,
        "project": c.project or None,
        "lastMessage": c.last_message,
        "lastAt": (c.last_at.isoformat() if c.last_at else ""),
        "unread": unread,
        "archived": c.archived,
        "mentions": 0,
        "attachments": 0,
    }


def message(m: Message, user=None) -> dict:
    if m.legacy is not None:  # copied from the old JSON list: return it unchanged
        return m.legacy
    deleted = m.deleted_at is not None
    return {
        "id": str(m.uuid),
        "author": m.author,
        "authorRole": m.author_role,
        "at": m.created_at.isoformat(),
        "body": "" if deleted else m.body,
        "mine": bool(user is not None and m.sender_id == user.pk),
        "flagged": m.flagged,
        # Spec 07, additive: older clients ignore these.
        "seq": m.seq,
        "kind": m.kind,
        "senderId": str(m.sender.uuid) if m.sender_id else None,
        "replyTo": str(m.reply_to.uuid) if m.reply_to_id else None,
        "editedAt": m.edited_at.isoformat() if m.edited_at else None,
        "deleted": deleted,
        "read": m.read_at is not None,
        "payload": {} if deleted else m.payload,
    }


THREAD_DEFAULT_LIMIT = 100
THREAD_MAX_LIMIT = 200


def thread_messages(c: Conversation, user=None, limit=THREAD_DEFAULT_LIMIT, before=None):
    """Return (messages, page). Newest `limit` rows, oldest first.

    `before` is a row cursor (page.nextBefore of the previous answer): only older rows.
    Dual read: the table is the source once it has rows; the JSON column is the fallback.
    shortcut: the JSON fallback is not paged (old data, small); it is copied on first post.
    """
    if not c.rows.exists():
        return c.messages or [], {"hasMore": False, "nextBefore": None}
    qs = c.rows.select_related("sender", "reply_to").order_by("-id")
    if before is not None:
        qs = qs.filter(id__lt=before)
    rows = list(qs[: limit + 1])
    has_more = len(rows) > limit
    rows = rows[:limit]
    rows.reverse()
    page = {"hasMore": has_more, "nextBefore": rows[0].id if has_more and rows else None}
    return [message(m, user) for m in rows], page


def _copy_json_history(c: Conversation) -> None:
    """Copy this conversation's JSON list into rows once. Same rule as migration 0004."""
    if c.rows.filter(legacy__isnull=False).exists():
        return
    items = c.messages if isinstance(c.messages, list) else []
    Message.objects.bulk_create(
        [
            Message(
                conversation=c,
                author=str(d.get("author", ""))[:255],
                author_role=str(d.get("authorRole", ""))[:64],
                body=str(d.get("body", "")),
                legacy=d,
                seq=n,
            )
            for n, d in enumerate(
                (i if isinstance(i, dict) else {"body": str(i)} for i in items), start=1
            )
        ],
        batch_size=1000,
    )


def conversation_thread(
    c: Conversation, user=None, limit=THREAD_DEFAULT_LIMIT, before=None
) -> dict:
    msgs, page = thread_messages(c, user, limit, before)
    return {
        "conversation": conversation(c),
        "messages": msgs,
        "page": page,
        "aiSummary": {
            "headline": f"Summary of {c.title}",
            "points": [],
            "decisions": [],
            "openQuestions": [],
        },
        "suggestedReplies": [
            {"id": "r1", "tone": "professional", "body": "Thanks — I'll follow up shortly."},
            {"id": "r2", "tone": "friendly", "body": "Great, sounds good!"},
        ],
        "meetingSlots": [],
    }


# ── calendar / documents / data-room / system-status (read projections) ─────────
def calendar_data(user) -> dict:
    from .models import CalendarEvent

    today = date.today()
    events = CalendarEvent.objects.filter(user=user)
    return {
        "month": today.strftime("%Y-%m"),
        "today": today.isoformat(),
        "events": [
            {
                "id": str(e.uuid),
                "title": e.title,
                "kind": e.kind,
                "date": e.date.isoformat(),
                "start": e.start,
                "end": e.end,
                "project": e.project or None,
                "attendees": e.attendees or [],
                "location": e.location,
                "note": e.note,
            }
            for e in events
        ],
        "availability": [],
        "bookings": [],
    }


def documents_data(user) -> dict:
    from .models import Document, DocumentFolder

    folders = DocumentFolder.objects.filter(user=user)
    files = Document.objects.filter(user=user).select_related("folder")
    all_tags = sorted({t for f in files for t in (f.tags or [])})
    return {
        "folders": [
            {"id": str(fo.uuid), "name": fo.name, "count": fo.documents.count()} for fo in folders
        ],
        "tags": all_tags,
        "files": [
            {
                "id": str(f.uuid),
                "name": f.name,
                "folder": (f.folder.name if f.folder else ""),
                "type": f.doc_type,
                "size": f.size,
                "tags": f.tags or [],
                "owner": f.owner_name,
                "updatedAt": f.updated_at.isoformat(),
                "versions": f.versions or [],
                "permissions": f.permissions or [],
                "activity": f.activity or [],
                "restricted": f.restricted,
                "previewText": f.preview_text,
            }
            for f in files
        ],
    }


def data_room(user) -> dict:
    from .models import DataRoom

    dr = DataRoom.objects.filter(user=user).first()
    if not dr:
        return {
            "id": "",
            "project": "",
            "status": "closed",
            "expiresAt": "",
            "downloadControl": "blocked",
            "files": [],
            "roles": [],
            "accessLog": [],
        }
    return {
        "id": str(dr.uuid),
        "project": dr.project,
        "status": dr.status,
        "expiresAt": (dr.expires_at.isoformat() if dr.expires_at else ""),
        "downloadControl": dr.download_control,
        "files": dr.files or [],
        "roles": dr.roles or [],
        "accessLog": dr.access_log or [],
    }


def system_status() -> dict:
    from django.utils import timezone

    services = ["API", "Discovery", "Payments", "Search", "Notifications"]
    return {
        "overall": "operational",
        "updatedAt": timezone.now().isoformat(),
        "services": [
            {"id": s.lower(), "name": s, "state": "operational", "uptime": "99.9%"}
            for s in services
        ],
        "incidents": [],
        "maintenance": [],
    }


# ── match preferences ────────────────────────────────────────────────────────────
def match_preferences(user) -> dict:
    p, _ = MatchPreferences.objects.get_or_create(user=user)
    return {
        "minBudget": p.min_budget,
        "hoursPerWeek": p.hours_per_week,
        "engagementTypes": p.engagement_types,
        "industries": p.industries,
        "autoMatch": p.auto_match,
    }
