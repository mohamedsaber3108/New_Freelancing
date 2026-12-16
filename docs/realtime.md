# Real-time messaging (Spec 07)

## Parts

- `asgi` compose service: `daphne config.asgi:application` on port 8001, `restart: unless-stopped`,
  `mem_limit: 512m`. nginx sends `/ws/` to it (`deploy/nginx.conf`, upstream `usam_asgi`).
  Everything else stays on `web` (gunicorn).
- Channel layer: Redis, `REALTIME_REDIS_URL` (compose: `redis://redis:6379/3`). The design says DB 2,
  but DB 2 already holds Celery results, so DB 3 is used. `web`, the workers and `asgi` must all see
  the same URL, because the `realtime.push` engine runs in a Celery worker and calls `group_send`.
- Without `REALTIME_REDIS_URL`, development and tests use the in-process layer.
  `config.settings.production` falls back to `REDIS_URL` so it never runs on the in-process layer.
- `apps/realtime/consumers.py`: `UserConsumer`, one socket per tab.
- `apps/platform/messaging.py`: post, edit, delete, read, missed events. Each change emits an outbox
  event (`message.created|updated|deleted|read`); `apps/engine/subscriptions.py` maps them to the
  engine `realtime.push`, which pushes to the `conv.<uuid>` group and an `unread` event to each other
  member's `user.<uuid>` group.

## Protocol

JSON text frames. The first frame must be `{"type":"auth","token":"<access JWT>"}`; the token is
never in the URL. No `auth` within `REALTIME_AUTH_TIMEOUT_S` (10 s) closes the socket with code 4401.

Client to server: `auth`, `subscribe`, `unsubscribe`, `typing`, `read`, `ping`.
Server to client: `auth.ok`, `auth.expired`, `subscribed`, `unsubscribed`, `message.new`,
`message.updated`, `message.deleted`, `message.read`, `typing`, `presence`, `presence.snapshot`, `unread`,
`notification`, `read.ok`, `pong`, `error {code}`.

Limits: 8 KB per frame (close 1009), 60 frames per 10 s (close 4429), 50 subscriptions per socket.
Origin must match `ALLOWED_HOSTS`.

Access tokens last 15 minutes. After the token's `exp` the server stops delivering and sends
`auth.expired` once; the client sends a fresh `auth` with a refreshed token on the same socket.
The user cannot change mid-socket.

Membership is checked on `subscribe`, on `typing` and `read`, and again for every conversation
event before it is sent, so removing a member stops their feed at once. A user who is not a member
and a conversation that does not exist get the same answer (`error not_found`).

## Missed events

`GET /api/v1/realtime/missed?conversation=<uuid>&after_seq=<n>&since=<serverTime>` returns
messages with `seq > n`, messages edited or deleted since `since`, `lastSeq`, `hasMore` and
`serverTime`. After a reconnect the client calls it for each open conversation, then keeps the new
`serverTime`. Reads and presence are not replayed; read state comes back with the thread GET.

## Masking before a contract

`apps/realtime/masking.py` (regular expressions; Presidio was not on the wave-2 allow-list) masks
phone numbers (Western, Arabic-Indic and Persian digits, spaced digits, digit words in English and
Arabic), emails, links, handles, messaging-app phrases and off-platform payment requests. It runs
on post and on edit. The original text is not stored. The sender gets `maskedNotice:
"contact_masked"` and the UI shows its own en/ar text. One `FraudSignal` (`contact_masked`,
severity `low`, `medium` from the third in 24 hours, no raw text) is written per masked message. No
ban. Masking does not apply when: a project with a contract or order links two members as client
and provider; staff are in the conversation; or the conversation has one member.

## Operating notes

- A restart of `asgi` drops every socket; clients reconnect with backoff and fetch what they missed.
- Rollback: stop the `asgi` service and remove the `/ws/` block. The REST API and the existing
  thread endpoints keep working, because the socket only carries pushes. `deploy/rollback.sh` does
  not stop `asgi` yet (it lists services by name): stop it by hand.
- Push latency is the outbox publish plus one Celery hop on `default`. Measure it with the load
  test below before relying on the 300 ms target.

## Load test

`scripts/loadtest/ws_load.py` opens N sockets and sends M messages per second, then prints
p50/p95/p99 time from HTTP send to WebSocket receive. Needs a conversation shared by the test
users. See the header of the script. Spec target: 500 sockets, 50 messages per second, p95 under
300 ms. It refuses to run without `--staging-confirmed` and refuses the production host name.

**Staging run: BLOCKED-OWNER.** It needs a staging host with the real stack (Redis channel layer,
a Celery worker, Postgres), test users and permission to raise the `thread_post` throttle there.
No result exists for the spec target.

### Local run (2026-12-15), what was measured

Setup: one daphne process, SQLite file, in-memory channel layer (capacity 100), eager Celery, one
conversation with 4 members, `config.settings.loadtest_local`, driven by `ws_load.py` from the same
host. Prepare with `scripts/loadtest/local_setup.py`. The host was shared and busy (load average
13 to 16 on 8 cores, 3 to 6 GB available memory throughout; daphne used 150 to 300 MB), so every
latency below is worse than an idle machine would give. Sockets used: up to 500. Memory never went
under 3 GB available while a run was going.

| Run | Recheck | Sockets | Msg/s | Sent / failed | Delivered of expected | p50 | p95 | p99 |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 s (default) | 100 | 2 | 40 / 0 | 318 of 4000 | 12.6 s | 19.9 s | 21.9 s |
| 2 | 60 s | 100 | 2 | 40 / 0 | 4000 of 4000 | 49 ms | 96 ms | 341 ms |
| 3 | 60 s | 250 | 5 | 92 / 8 | 18470 of 23000 | 196 ms | 635 ms | 4.1 s |
| 4 | 60 s | 250 | 10 | 127 / 73 | 18958 of 31750 | 3.0 s | 7.0 s | 8.1 s |
| 5 | 60 s | 500 | 10 | 103 / 97 | 1722 of 36256 (352 of 500 connected) | 28 s | 42 s | 45 s |
| 6 | 60 s | 500 | 2 | 40 / 0 | 0 of 20000 (500 connected, 120 s settle, 60 s tail) | n/a | n/a | n/a |

"Recheck" is `REALTIME_MEMBER_RECHECK_S`. Failed POSTs: the daphne log of the first 10 msg/s run shows `database is locked` (SQLite). The
log of each other run was not checked, so the cause of their failures is not confirmed. The same
100 socket setup was also run once at 10 msg/s for 20 s before the table runs: 157 sent, 43 failed,
36 deliveries, p50 19 s.

What this shows, and what it does not:

- **Not met, not proven either way.** The spec target (500 sockets, 50 msg/s, p95 under 300 ms)
  was not reached in this setup: 500 sockets never got a delivery in run 6, and 250 sockets at
  10 msg/s took seconds. This setup is single process and single threaded for database work, with
  SQLite, so it is a floor for what the code can do, not a measure of staging.
- **First bottleneck, fixed behind a setting.** `conv_event` asked the database "is this user still
  a member" once per socket per event. At 100 sockets and 2 msg/s that is 200 queries a second on
  one thread, and it fell 12 s behind (run 1). `REALTIME_MEMBER_RECHECK_S=60` asks once per
  minute per socket and the same load ran at p95 96 ms with every delivery arriving (run 2). The
  price: a member removed from a conversation keeps receiving its events for up to that many
  seconds. The default stays 0 (check every time) so nothing changes until the owner chooses;
  `tests/test_realtime_recheck.py` covers both behaviours. A removal event that tells the socket
  to drop the conversation would give both speed and an immediate stop: not built.
- **Second bottleneck, fixed (see "Local run after the presence fix" below).** Every subscribe sent
  a presence event to every subscribed socket, so joining N sockets cost N squared deliveries
  (250,000 at 500 sockets; the in-memory layer's per-channel capacity of 100 filled and later
  messages were dropped).
- The in-memory layer, SQLite and one process are all different from staging. Redis, Postgres and
  several workers will change the numbers in both directions. Repeat on staging before using any of
  these figures.

### Presence fix (Spec 07 task 12)

- A socket that subscribes gets **one** `presence.snapshot` frame
  (`{"type": "presence.snapshot", "conversation_id", "online": [user ids], "truncated": bool}`)
  instead of one `presence` event per member.
- The other members hear `presence` only when a user's **first** socket joins or **last** socket
  leaves. Counters are per (conversation, user) in the Django cache
  (`apps/realtime/services.py: presence_join / presence_leave`), so a second tab is silent. A
  socket never receives its own presence or typing echo.
- Fan-out cap: a conversation with more than `REALTIME_PRESENCE_FANOUT_MAX` members (default 50)
  gets the snapshot (first 50 members, `truncated: true`) and no join/leave events.
- Counters expire after `REALTIME_PRESENCE_TTL_S` (default 600) and `ping` refreshes them, so a
  crashed worker's users go offline by themselves. The cache is not transactional: a rare race can
  leave a count off by one until it expires.
- Tests: `backend/tests/test_realtime_presence.py` (4 tests) and the updated
  `test_realtime_recheck.py`.

### Local run after the presence fix (2026-12-15), what was measured

Same setup as above (one daphne process, SQLite, in-memory layer capacity 100, eager Celery, one
conversation, 4 members/tokens, `REALTIME_MEMBER_RECHECK_S=60`, `ws_load.py` from the same host,
shared and busy machine). Memory available stayed between 10.8 and 14.5 GB (`free -m` "available";
the "free" column showed 1.9 to 4.8 GB because of page cache). Every run used 20 s of posting.

| Run | Sockets | Msg/s | Sent / failed | Delivered of expected | p50 | p95 | p99 |
|---|---|---|---|---|---|---|---|
| A | 100 | 2 | 40 / 0 | 4000 of 4000 | 44 ms | 153 ms | 435 ms |
| B | 250 | 5 | 95 / 5 | 23250 of 23750 | 317 ms | 1751 ms | 1809 ms |
| C | 500 | 2 | 40 / 0 | 0 of 20000 (settle 60 s, tail 30 s) | n/a | n/a | n/a |
| D | 500 | 2 | 36 / 4 | 18000 of 18000 (settle 10 s, tail 10 s) | 1690 ms | 3710 ms | 3832 ms |
| E | 500 | 2 | 39 / 1 | 19000 of 19500 (settle 90 s, tail 30 s, daphne `--ping-timeout 600`) | 3924 ms | 5045 ms | 5503 ms |

What this shows:

- **Presence is no longer what stops 500 sockets.** Runs D and E deliver every message that was
  accepted to all 500 sockets (D: 36 x 500; E: 38 x 500 of 39 x 500 expected, one message
  of the 39 that were accepted was not delivered, cause not looked into). Before, 500 sockets got
  nothing (run 6).
- **The spec target is still not met.** p95 was 3.7 s and 5.0 s at 500 sockets and 2 msg/s, 1.75 s
  at 250 sockets and 5 msg/s; only 100 sockets at 2 msg/s is near it (153 ms). 50 msg/s was not
  tried: at 2 to 5 msg/s the single-process setup is already past 300 ms. Each message costs one
  membership query plus one send per socket on one event loop, with SQLite.
- **Failed posts** (runs B, D, E: 5, 4, 1) are `database is locked` errors from SQLite in the daphne
  log (9 "Internal Server Error" entries for A to D, 2 "database is locked" lines for E, which I
  did not map one to one).
- **Run C: sockets were closed by the server.** With default daphne settings the 500 sockets were
  disconnected about 42 s after connecting, before the first post (daphne log: all `WSDISCONNECT`
  lines come before the first POST of that run). Run E, with `--ping-timeout 600` and a longer
  settle, did not lose them. The reason daphne closed them (ping timeout while the loop was busy
  is my reading) was not confirmed. A long settle with default settings therefore measures nothing
  at 500 sockets; use a short settle or raise the ping timeout.
- At teardown the load script prints one `ConnectionResetError` per socket when it closes them;
  that is noise.
- Still one process, SQLite, in-memory layer: not staging. **Staging run: BLOCKED-OWNER** (staging
  host, Redis layer, Celery worker, Postgres, test users, throttle raise). No result exists for
  the spec target.

Commands: from `backend/`, `LOADTEST_DB=/tmp/lt.sqlite3 DJANGO_SETTINGS_MODULE=config.settings.loadtest_local
python ../scripts/loadtest/local_setup.py --users 4 --tokens-file /tmp/lt-tokens.txt`, then start
`daphne -b 127.0.0.1 -p 8765 config.asgi:application` with the same two variables (and
`REALTIME_MEMBER_RECHECK_S=60` for runs 2 to 6), then
`python scripts/loadtest/ws_load.py --base http://127.0.0.1:8765 --conversation <uuid>
--tokens-file /tmp/lt-tokens.txt --sockets 250 --rate 5 --duration 20 --settle 30 --tail 20
--staging-confirmed`.
