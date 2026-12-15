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
`message.updated`, `message.deleted`, `message.read`, `typing`, `presence`, `unread`,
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

## Load test (not run)

`scripts/loadtest/ws_load.py` opens N sockets and sends M messages per second, then prints
p50/p95/p99 time from HTTP send to WebSocket receive. Needs staging credentials and a
conversation shared by the test users. See the header of the script. Spec target: 500 sockets,
50 messages per second, p95 under 300 ms. It refuses to run without `--staging-confirmed` and
refuses the production host name.

Results on the spec target: not recorded (no staging run in this PR). A local smoke run only
proved the script and the stack work together: one daphne process, SQLite, in-memory layer and
eager Celery, 20 sockets, 10 messages per second for 5 s gave p50 38 ms, p95 55 ms, p99 290 ms,
960 of 980 deliveries and 1 failed POST. That is not the target configuration (Redis layer,
Celery worker hop, Postgres), so it says nothing about the 300 ms goal.
