#!/usr/bin/env python3
"""
WebSocket load test for /ws/ (Spec 07 task 12). Standard library only. Staging run: BLOCKED-OWNER. A local run is in docs/realtime.md.

Target (spec): 500 concurrent sockets, 50 messages per second, p95 delivery under 300 ms.

What it does
  1. Opens --sockets WebSockets, authenticates each with a token (first frame, as the app does)
     and subscribes to one conversation.
  2. Sends --rate messages per second for --duration seconds over HTTP (POST /platform/thread/<id>)
     from the --tokens users, round robin. Each body is "lt-<n>" so it is not masked.
  3. Every socket records when it sees each `message.new`. Latency = receive time on that socket
     minus the time just before the POST was sent (one clock, this process).
  4. Prints one JSON line: sockets connected, messages sent, deliveries, p50/p95/p99 in ms.

Setup (staging only)
  - One conversation whose members include every user in the tokens file (add 2 or more users).
    Put the users on the same contract (or staff) so masking is not in play; the body avoids
    digits anyway.
  - tokens file: one access token per line. Tokens last 15 minutes: keep --duration short or
    mint fresh ones. With fewer tokens than sockets, tokens are reused across sockets.
  - Raise the `thread_post` throttle (30/min per user) on staging, or the senders get 429.
    Count of 429s is reported as `throttled`; a high number means the result is not valid.

Run
  python scripts/loadtest/ws_load.py --base https://staging.example.com \
      --conversation <uuid> --tokens-file tokens.txt --sockets 500 --rate 50 --duration 60 \
      --staging-confirmed

Refuses to run without --staging-confirmed, and refuses the production host name.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import ssl
import statistics
import struct
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

PRODUCTION_HOSTS = {"freelancing-platform.usamif.com"}


# ── minimal RFC 6455 client ─────────────────────────────────────────────────────
def encode_frame(text: str, opcode: int = 1) -> bytes:
    """One masked client frame."""
    payload = text.encode("utf-8")
    head = bytes([0x80 | opcode])
    n = len(payload)
    if n < 126:
        head += bytes([0x80 | n])
    elif n < 65536:
        head += bytes([0x80 | 126]) + struct.pack("!H", n)
    else:
        head += bytes([0x80 | 127]) + struct.pack("!Q", n)
    mask = os.urandom(4)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))


async def read_frame(reader: asyncio.StreamReader) -> tuple[int, bytes]:
    """One server frame (never masked). Returns (opcode, payload)."""
    b1, b2 = await reader.readexactly(2)
    opcode, n = b1 & 0x0F, b2 & 0x7F
    if n == 126:
        (n,) = struct.unpack("!H", await reader.readexactly(2))
    elif n == 127:
        (n,) = struct.unpack("!Q", await reader.readexactly(8))
    return opcode, await reader.readexactly(n) if n else b""


class Socket:
    def __init__(self, url: str, token: str, conversation: str, on_message):
        self.url, self.token, self.conversation, self.on_message = url, token, conversation, on_message
        self.writer: asyncio.StreamWriter | None = None
        self.ok = False

    async def run(self, ready: asyncio.Event | None = None):
        u = urlparse(self.url)
        secure = u.scheme in ("wss", "https")
        port = u.port or (443 if secure else 80)
        reader, writer = await asyncio.open_connection(
            u.hostname, port, ssl=ssl.create_default_context() if secure else None
        )
        self.writer = writer
        key = base64.b64encode(os.urandom(16)).decode()
        origin = f"{'https' if secure else 'http'}://{u.hostname}"
        writer.write(
            (
                f"GET {u.path or '/'} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\n"
                f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
                f"Origin: {origin}\r\n\r\n"
            ).encode()
        )
        status = await reader.readuntil(b"\r\n\r\n")
        if b" 101 " not in status.split(b"\r\n")[0]:
            raise ConnectionError(status.split(b"\r\n")[0].decode())
        writer.write(encode_frame(json.dumps({"type": "auth", "token": self.token})))
        while True:
            opcode, payload = await read_frame(reader)
            if opcode == 8:
                return
            if opcode == 9:  # ping
                writer.write(encode_frame(payload.decode("latin-1"), opcode=10))
                continue
            if opcode != 1:
                continue
            event = json.loads(payload)
            kind = event.get("type")
            if kind == "auth.ok":
                writer.write(
                    encode_frame(json.dumps({"type": "subscribe", "conversation_id": self.conversation}))
                )
            elif kind == "subscribed":
                self.ok = True
                if ready is not None:
                    ready.set()
            elif kind == "message.new":
                self.on_message(time.perf_counter(), event["message"]["body"])


# ── test driver ─────────────────────────────────────────────────────────────────
def post_message(base: str, conversation: str, token: str, body: str) -> int:
    req = urllib.request.Request(
        f"{base}/api/v1/platform/thread/{conversation}",
        data=json.dumps({"body": body}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except OSError:
        return 0


def percentile(values: list[float], p: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(p / 100 * (len(ordered) - 1))))]


async def main(args) -> dict:
    base = args.base.rstrip("/")
    ws_url = base.replace("https://", "wss://").replace("http://", "ws://") + "/ws/"
    tokens = [t.strip() for t in open(args.tokens_file) if t.strip()]
    if not tokens:
        raise SystemExit("tokens file is empty")

    sent_at: dict[str, float] = {}
    latencies: list[float] = []

    def on_message(received: float, body: str):
        t0 = sent_at.get(body)
        if t0 is not None:
            latencies.append((received - t0) * 1000)

    sockets = [
        Socket(ws_url, tokens[i % len(tokens)], args.conversation, on_message)
        for i in range(args.sockets)
    ]
    tasks = []
    for s in sockets:  # ramp up: 50 sockets per second so the test measures steady state
        tasks.append(asyncio.create_task(s.run()))
        if len(tasks) % 50 == 0:
            await asyncio.sleep(1)
    await asyncio.sleep(args.settle)  # let the join storm (presence events) drain first
    connected = sum(1 for s in sockets if s.ok)

    loop = asyncio.get_running_loop()
    total = int(args.rate * args.duration)
    codes: list[int] = []
    start = time.perf_counter()
    pending = []
    for n in range(total):
        body = f"lt-{n}"
        sent_at[body] = time.perf_counter()
        token = tokens[n % len(tokens)]
        pending.append(
            loop.run_in_executor(None, post_message, base, args.conversation, token, body)
        )
        await asyncio.sleep(max(0.0, start + (n + 1) / args.rate - time.perf_counter()))
    codes = await asyncio.gather(*pending)
    await asyncio.sleep(args.tail)  # let the last pushes arrive
    for s in sockets:
        if s.writer:
            s.writer.close()

    ok = sum(1 for c in codes if c == 201)
    return {
        "sockets_requested": args.sockets,
        "sockets_connected": connected,
        "messages_sent": ok,
        "throttled": sum(1 for c in codes if c == 429),
        "failed": sum(1 for c in codes if c not in (201, 429)),
        "deliveries": len(latencies),
        "expected_deliveries": ok * connected,
        "p50_ms": round(percentile(latencies, 50), 1),
        "p95_ms": round(percentile(latencies, 95), 1),
        "p99_ms": round(percentile(latencies, 99), 1),
        "mean_ms": round(statistics.fmean(latencies), 1) if latencies else None,
        "target_p95_ms": 300,
    }


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="USAM WebSocket load test (staging only)")
    p.add_argument("--base", required=True, help="https://staging.example.com")
    p.add_argument("--conversation", required=True, help="conversation uuid")
    p.add_argument("--tokens-file", required=True)
    p.add_argument("--sockets", type=int, default=500)
    p.add_argument("--rate", type=float, default=50.0, help="messages per second")
    p.add_argument("--duration", type=int, default=60, help="seconds")
    p.add_argument("--settle", type=float, default=3.0, help="seconds to wait after the ramp")
    p.add_argument("--tail", type=float, default=3.0, help="seconds to wait after the last post")
    p.add_argument("--staging-confirmed", action="store_true")
    args = p.parse_args(argv)
    host = urlparse(args.base).hostname or ""
    if not args.staging_confirmed:
        p.error("pass --staging-confirmed to say this is a staging host")
    if host in PRODUCTION_HOSTS:
        p.error(f"{host} is production; this test must not run there")
    return args


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main(parse_args()))))
    sys.exit(0)
