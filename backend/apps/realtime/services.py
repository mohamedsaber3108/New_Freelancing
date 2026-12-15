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


def is_member(user, conversation_uuid) -> bool:
    from apps.platform.models import Conversation

    try:
        return Conversation.objects.filter(uuid=conversation_uuid, members=user).exists()
    except (ValueError, TypeError):  # a malformed uuid is not a member
        return False
