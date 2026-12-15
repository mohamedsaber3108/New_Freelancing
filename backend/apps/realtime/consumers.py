"""
One WebSocket per browser tab (Spec 07 requirement 1).

Protocol (JSON text frames, client to server):
  {"type": "auth", "token": "<JWT access token>"}     must be the first frame
  {"type": "subscribe", "conversation_id": "<uuid>"}
  {"type": "unsubscribe", "conversation_id": "<uuid>"}
  {"type": "typing", "conversation_id": "<uuid>", "typing": true}
  {"type": "read", "conversation_id": "<uuid>", "message_id": "<uuid>"}
  {"type": "ping"}

Server to client: auth.ok, auth.expired, subscribed, unsubscribed, message.new,
message.updated, message.deleted, message.read, typing, presence, presence.snapshot, unread,
notification,
error {code}, pong.

Rules: no frame but `auth` is accepted before authentication; a socket that does not
authenticate in REALTIME_AUTH_TIMEOUT_S is closed (4401). An expired token stops delivery until
the client sends a fresh `auth`. Membership is checked on subscribe and again before every
conversation event is delivered or sent.

shortcut: typing and presence are fan-out only (not stored). Presence is per subscribed
conversation, not a global "online" list. A subscribe answers with one `presence.snapshot` for
the joiner; the other members hear `presence` only when a user's first socket joins or last
socket leaves, and not at all in a conversation above REALTIME_PRESENCE_FANOUT_MAX members.
Per-socket flood limit is an in-memory counter.
"""

from __future__ import annotations

import asyncio
import time
import uuid as uuid_lib

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings

from apps.core import telemetry

from . import services
from .auth import authenticate_token

MAX_FRAME_BYTES = 8192
MAX_SUBSCRIPTIONS = 50
FLOOD_LIMIT = 60  # frames
FLOOD_WINDOW_S = 10

CLOSE_UNAUTHENTICATED = 4401
CLOSE_FLOOD = 4429
CLOSE_TOO_BIG = 1009


class UserConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = None
        self.token_exp = 0
        self.subscribed: set[str] = set()
        self._presence_big: dict[str, bool] = {}  # conversation -> too big for join/leave events
        self._presence_touched = time.monotonic()
        self._checked: dict[str, float] = {}  # conversation -> last time membership was confirmed
        self._expired_sent = False
        self._frames: list[float] = []
        await self.accept()
        await sync_to_async(telemetry.ws_connected, thread_sensitive=False)(self.channel_name)
        self._deadline = asyncio.create_task(self._auth_deadline())

    async def _auth_deadline(self):
        await asyncio.sleep(settings.REALTIME_AUTH_TIMEOUT_S)
        if self.user is None:
            await self.close(code=CLOSE_UNAUTHENTICATED)

    async def disconnect(self, code):
        task = getattr(self, "_deadline", None)
        if task:
            task.cancel()
        await sync_to_async(telemetry.ws_disconnected, thread_sensitive=False)(self.channel_name)
        if self.user is not None:
            for conv in list(self.subscribed):
                await self._presence_leave(conv)
            await self.channel_layer.group_discard(
                services.user_group(self.user), self.channel_name
            )
            for conv in list(self.subscribed):
                await self.channel_layer.group_discard(services.conv_group(conv), self.channel_name)

    # ── incoming ────────────────────────────────────────────────────────────────
    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        if bytes_data is not None or text_data is None:
            return await self._error("bad_frame")
        if len(text_data.encode("utf-8")) > MAX_FRAME_BYTES:
            return await self.close(code=CLOSE_TOO_BIG)
        now = time.monotonic()
        self._frames = [t for t in self._frames if now - t < FLOOD_WINDOW_S]
        self._frames.append(now)
        if len(self._frames) > FLOOD_LIMIT:
            return await self.close(code=CLOSE_FLOOD)
        try:
            content = await self.decode_json(text_data)
        except ValueError:
            return await self._error("bad_frame")
        await self.receive_json(content)

    async def receive_json(self, content, **kwargs):
        if not isinstance(content, dict):
            return await self._error("bad_frame")
        kind = content.get("type")
        if kind == "auth":
            return await self._auth(content.get("token"))
        if self.user is None:
            return await self.close(code=CLOSE_UNAUTHENTICATED)
        if self._token_expired():
            return await self._send_expired()
        handler = {
            "subscribe": self._subscribe,
            "unsubscribe": self._unsubscribe,
            "typing": self._typing,
            "read": self._read,
            "ping": self._ping,
        }.get(kind)
        if handler is None:
            return await self._error("unknown_type")
        await handler(content)

    async def _auth(self, token):
        user, exp = await database_sync_to_async(authenticate_token)(token)
        if user is None:
            return await self.close(code=CLOSE_UNAUTHENTICATED)
        if self.user is not None and user.pk != self.user.pk:
            return await self.close(code=CLOSE_UNAUTHENTICATED)  # no switching users mid-socket
        first = self.user is None
        self.user, self.token_exp, self._expired_sent = user, exp, False
        if first:
            await self.channel_layer.group_add(services.user_group(user), self.channel_name)
        await self.send_json({"type": "auth.ok", "user_id": str(user.uuid), "exp": exp})

    def _token_expired(self) -> bool:
        return bool(self.token_exp) and time.time() >= self.token_exp

    async def _send_expired(self):
        if not self._expired_sent:
            self._expired_sent = True
            await self.send_json({"type": "auth.expired"})

    async def _conversation_id(self, content):
        raw = content.get("conversation_id")
        try:
            return str(uuid_lib.UUID(str(raw)))
        except ValueError:
            await self._error("bad_conversation")
            return None

    async def _member(self, conv: str) -> bool:
        return await database_sync_to_async(services.is_member)(self.user, conv)

    async def _subscribe(self, content):
        conv = await self._conversation_id(content)
        if conv is None:
            return
        if len(self.subscribed) >= MAX_SUBSCRIPTIONS and conv not in self.subscribed:
            return await self._error("too_many_subscriptions")
        if not await self._member(conv):
            return await self._error("not_found", conversation_id=conv)  # same for "not yours"
        if conv not in self.subscribed:
            self.subscribed.add(conv)
            await self.channel_layer.group_add(services.conv_group(conv), self.channel_name)
            first = await sync_to_async(services.presence_join, thread_sensitive=False)(
                conv, str(self.user.uuid)
            )
            snap = await database_sync_to_async(services.presence_snapshot)(
                conv, settings.REALTIME_PRESENCE_FANOUT_MAX
            )
            self._presence_big[conv] = snap["big"]
            if first and not snap["big"]:
                await self._broadcast_presence(conv, online=True)
        else:
            snap = await database_sync_to_async(services.presence_snapshot)(
                conv, settings.REALTIME_PRESENCE_FANOUT_MAX
            )
        await self.send_json({"type": "subscribed", "conversation_id": conv})
        # One snapshot for the joiner instead of one event per member (was N squared on a join).
        await self.send_json(
            {
                "type": "presence.snapshot",
                "conversation_id": conv,
                "online": snap["online"],
                "truncated": snap["big"],
            }
        )

    async def _unsubscribe(self, content):
        conv = await self._conversation_id(content)
        if conv is None:
            return
        if conv in self.subscribed:
            await self._presence_leave(conv)
            self.subscribed.discard(conv)
            await self.channel_layer.group_discard(services.conv_group(conv), self.channel_name)
        await self.send_json({"type": "unsubscribed", "conversation_id": conv})

    async def _typing(self, content):
        conv = await self._conversation_id(content)
        if conv is None:
            return
        if conv not in self.subscribed or not await self._member(conv):
            return await self._error("not_found", conversation_id=conv)
        await self._group_event(
            conv,
            {
                "type": "typing",
                "conversation_id": conv,
                "user_id": str(self.user.uuid),
                "typing": bool(content.get("typing", True)),
            },
        )

    async def _read(self, content):
        conv = await self._conversation_id(content)
        if conv is None:
            return
        if conv not in self.subscribed or not await self._member(conv):
            return await self._error("not_found", conversation_id=conv)
        marked = await database_sync_to_async(self._mark_read)(conv, content.get("message_id"))
        if marked is None:
            return await self._error("not_found", conversation_id=conv)
        await self.send_json({"type": "read.ok", "conversation_id": conv, "count": marked})

    def _mark_read(self, conv: str, message_id):
        from apps.platform import messaging
        from apps.platform.models import Conversation

        c = Conversation.objects.filter(uuid=conv, members=self.user).first()
        try:
            uuid_lib.UUID(str(message_id))
            return messaging.mark_read(c, self.user, message_id) if c else None
        except (ValueError, messaging.MessageError):
            return None

    async def _ping(self, content):
        now = time.monotonic()
        if now - self._presence_touched > settings.REALTIME_PRESENCE_TTL_S / 3:
            self._presence_touched = now
            for conv in list(self.subscribed):
                await sync_to_async(services.presence_touch, thread_sensitive=False)(
                    conv, str(self.user.uuid)
                )
        await self.send_json({"type": "pong"})

    # ── outgoing: events from the channel layer ─────────────────────────────────
    async def push(self, message):
        """A user-group event (notification, unread badge). Held back while the token is stale."""
        if self.user is None:
            return
        if self._token_expired():
            return await self._send_expired()
        await self.send_json(message["event"])

    async def conv_event(self, message):
        """A conversation event. Delivered only to a subscribed socket whose user is still a
        member, so removing someone from a conversation stops their feed at once."""
        if self.user is None:
            return
        conv = message["conversation_id"]
        event = message["event"]
        if event.get("type") in ("typing", "presence") and event.get("user_id") == str(
            self.user.uuid
        ):
            return  # no echo of your own typing or presence (another tab of yours included)
        if self._token_expired():
            return await self._send_expired()
        if conv not in self.subscribed:
            return
        if not await self._still_member(conv):
            await self._presence_leave(conv)
            self.subscribed.discard(conv)
            self._checked.pop(conv, None)
            await self.channel_layer.group_discard(services.conv_group(conv), self.channel_name)
            return
        await self.send_json(event)

    async def _still_member(self, conv: str) -> bool:
        """Membership check for one delivery. With REALTIME_MEMBER_RECHECK_S = 0 (the default) it
        asks the database every time, so a removed member stops at once. A positive value trusts
        the last answer for that many seconds: far fewer queries on a busy thread (the first
        bottleneck found by the local load run, docs/realtime.md), at the price of a removed
        member receiving events for up to that long."""
        window = settings.REALTIME_MEMBER_RECHECK_S
        now = time.monotonic()
        if window > 0 and now - self._checked.get(conv, -window) < window:
            return True
        ok = await self._member(conv)
        if ok:
            self._checked[conv] = now
        return ok

    # ── helpers ─────────────────────────────────────────────────────────────────
    async def _group_event(self, conv: str, event: dict):
        await self.channel_layer.group_send(
            services.conv_group(conv),
            {"type": "conv.event", "conversation_id": conv, "event": event},
        )

    async def _presence_leave(self, conv: str):
        last = await sync_to_async(services.presence_leave, thread_sensitive=False)(
            conv, str(self.user.uuid)
        )
        if last and not self._presence_big.pop(conv, False):
            await self._broadcast_presence(conv, online=False)

    async def _broadcast_presence(self, conv: str, online: bool):
        await self._group_event(
            conv,
            {
                "type": "presence",
                "conversation_id": conv,
                "user_id": str(self.user.uuid),
                "online": online,
            },
        )

    async def _error(self, code: str, **extra):
        await self.send_json({"type": "error", "code": code, **extra})
