"""Group names, push helper and the membership check shared by the consumer and the engine."""

from __future__ import annotations

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def user_group(user) -> str:
    return f"user.{user.uuid}"


def user_group_id(user_uuid) -> str:
    return f"user.{user_uuid}"


def conv_group(conversation_uuid) -> str:
    return f"conv.{conversation_uuid}"


def push_group(group: str, event: dict) -> None:
    """Send `event` to every socket in `group`. The consumer's `push` handler delivers it."""
    layer = get_channel_layer()
    async_to_sync(layer.group_send)(group, {"type": "push", "event": event})


def push_conversation(conversation_uuid, event: dict) -> None:
    """Conversation events go through `conv_event`, which re-checks membership per socket."""
    layer = get_channel_layer()
    async_to_sync(layer.group_send)(
        conv_group(conversation_uuid),
        {"type": "conv.event", "conversation_id": str(conversation_uuid), "event": event},
    )


# ── presence ───────────────────────────────────────────────────────────────────
# One counter per (conversation, user) in the Django cache (Redis in production), so a user with
# several tabs or sockets is "online" once and the other members hear only the first join and the
# last leave. A new socket gets one snapshot instead of one event per member.
# shortcut: counters expire after REALTIME_PRESENCE_TTL_S (refreshed by `ping`), so a crashed
# worker's users go offline by themselves; the cache is not transactional, so a rare race can
# leave a count off by one until it expires.


def _presence_key(conversation_uuid, user_uuid) -> str:
    return f"rt:pres:{conversation_uuid}:{user_uuid}"


def presence_join(conversation_uuid, user_uuid) -> bool:
    """Count one more socket for the user. True when this is the user's first one."""
    from django.conf import settings
    from django.core.cache import cache

    key = _presence_key(conversation_uuid, user_uuid)
    if cache.add(key, 1, settings.REALTIME_PRESENCE_TTL_S):
        return True
    try:
        cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, settings.REALTIME_PRESENCE_TTL_S)
        return True
    return False


def presence_leave(conversation_uuid, user_uuid) -> bool:
    """Count one socket less. True when it was the user's last one."""
    from django.core.cache import cache

    key = _presence_key(conversation_uuid, user_uuid)
    try:
        left = cache.decr(key)
    except ValueError:
        return True
    if left <= 0:
        cache.delete(key)
        return True
    return False


def presence_touch(conversation_uuid, user_uuid) -> None:
    from django.conf import settings
    from django.core.cache import cache

    cache.touch(_presence_key(conversation_uuid, user_uuid), settings.REALTIME_PRESENCE_TTL_S)


def presence_snapshot(conversation_uuid, limit: int) -> dict:
    """Who is online in the conversation, for a socket that just joined. Looks at the first
    `limit` members only. `big` is True when the conversation has more members than `limit`: it
    gets snapshots but no per-join or per-leave events."""
    from django.core.cache import cache

    from apps.platform.models import Conversation

    conv = Conversation.objects.filter(uuid=conversation_uuid).first()
    if conv is None:
        return {"online": [], "big": False}
    ids = [str(u) for u in conv.members.order_by("pk").values_list("uuid", flat=True)[: limit + 1]]
    big = len(ids) > limit
    ids = ids[:limit]
    keys = {_presence_key(conversation_uuid, u): u for u in ids}
    found = cache.get_many(list(keys))
    return {"online": [keys[k] for k in keys if k in found], "big": big}


def is_member(user, conversation_uuid) -> bool:
    from apps.platform.models import Conversation

    try:
        return Conversation.objects.filter(uuid=conversation_uuid, members=user).exists()
    except (ValueError, TypeError):  # a malformed uuid is not a member
        return False
