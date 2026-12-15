"""`realtime.push`: turn a chat outbox event into WebSocket pushes (Spec 07 design).

No WebSocket logic lives in views. Domain code emits `message.*` events; this engine runs on
the `default` queue and calls the channel layer. The engine is idempotent per event id, and a
duplicate push is harmless anyway because clients de-duplicate by message id and seq.
"""

from __future__ import annotations

from apps.engine.registry import register

from .services import push_conversation, push_group, user_group_id

_EVENT_TYPES = {
    "message.created": "message.new",
    "message.updated": "message.updated",
    "message.deleted": "message.deleted",
    "message.read": "message.read",
}


@register(
    "realtime.push",
    queue="default",
    timeout_s=30,
    max_retries=5,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def push(payload: dict) -> dict:
    kind = _EVENT_TYPES.get(payload["event_type"])
    if kind is None:
        return {"skipped": "unknown event"}
    body = payload["payload"]
    conv_id = body["conversation_id"]
    event = {"type": kind, "conversation_id": conv_id}
    if kind == "message.read":
        event.update(reader_id=body["reader_id"], up_to_seq=body["up_to_seq"], at=body["at"])
    else:
        event["message"] = body["message"]
    push_conversation(conv_id, event)
    if kind == "message.new":  # the navigation badge: everyone but the sender gets +1
        for member in body["member_ids"]:
            if member != body["sender_id"]:
                push_group(
                    user_group_id(member),
                    {"type": "unread", "conversation_id": conv_id, "delta": 1},
                )
    return {"event": kind}


@register(
    "calls.recap",
    queue="default",
    timeout_s=300,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def recap(payload: dict) -> dict:
    """A call recording is ready: transcribe and build the recap (Spec 07 req 6.2)."""
    from . import calls
    from .models import CallRoom

    room = CallRoom.objects.filter(uuid=payload["payload"]["room_id"]).first()
    if room is None or room.recap_status == "ready":
        return {"skipped": "no room or recap already made"}
    return {"recap": calls.run_recap(room)}
