# Calls (Spec 07 task 11)

Video calls through LiveKit. Server side only; the client needs npm packages (see
`docs/uppy-livekit-plan.md`). **Off by default**: `CALLS_ENABLED=false` makes every calls route
answer 404 and the webhook answer 404.

## Settings (environment only)

| Name | Purpose |
|---|---|
| `CALLS_ENABLED` | Master switch (shown in the admin flags screen as `realtime.calls`). |
| `LIVEKIT_URL` | `wss://...` the browser connects to. |
| `LIVEKIT_API_URL` | `https://...` server API, used for Egress (recording). |
| `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | Sign join tokens and check webhooks. Without them the token route answers 503. |
| `CALL_TOKEN_TTL_SECONDS` | Join token life, default 600. |
| `CALL_MAX_MINUTES` | Billing cap per call, default 240. |
| `CALL_RECORDING_BUCKET`, `_REGION`, `_ACCESS_KEY`, `_SECRET` | S3 bucket LiveKit Egress writes to. Without them recording answers 503. |
| `CALL_TRANSCRIPTION_PROVIDER` | Empty by default. No provider ships: see below. |

## API (all under `/api/v1`, signed-in members only, 404 for anyone else)

- `POST /calls/rooms` `{conversationId}` or `{projectId}`: opens a room, or returns the open one.
  Members of the conversation, or the project's client and provider owner.
- `GET /calls/rooms/<id>`: state, consent count, billable minutes, recap.
- `POST /calls/rooms/<id>/token`: a LiveKit access token (HS256 JWT, `video.roomJoin`, 10 minutes,
  identity = user uuid). No `roomRecord` or `roomAdmin` grant.
- `POST /calls/rooms/<id>/consent` `{recording: true|false}`.
- `POST /calls/rooms/<id>/recording/start`: only when every member said yes. Starts an audio only
  room composite Egress to the bucket. One member saying no while recording stops it.
- `POST /calls/rooms/<id>/end`: ends the room once and meters it.
- `POST /calls/webhook` (LiveKit): header is a JWT signed with the API secret whose `sha256` claim
  is the base64 SHA-256 of the body. `participant_joined` starts the clock, `room_finished` ends
  the room, `egress_ended` marks the recording ready or failed.

## Metering

`billable_minutes` = whole minutes from the first join to the end, rounded up, capped by
`CALL_MAX_MINUTES`; 0 if nobody joined. The first end wins (an end click and a webhook cannot
count twice). The outbox event `call.ended` carries `room_id` and `billable_minutes`. Billing a
paid consultation from it belongs to Spec 11.

## Recap

When a recording is ready, `call.recording_ready` runs the `calls.recap` engine. With no
transcription provider the room waits with `recap_status = needs_transcript`. `submit_transcript`
(called by a provider adapter, or by staff tooling) builds the recap from `apps/realtime/recap.py`
(decisions, action items with owner, proposed changes, open questions, same keys as
`apps/ai/prompts/meeting.recap/v1.md`), stores it on the room, and notifies the members. The
transcript text is not stored. The recap shows in the project workspace (`calls`) and in the
handover pack (`callDecisions`). It is the deterministic baseline: registering `meeting.recap` as
a Dalel engine with a model refine belongs to Spec 05.

## BLOCKED-OWNER

A LiveKit Cloud project (or a self hosted server), its URL and API key and secret, an S3 bucket
and keys for Egress, a decision on the transcription provider and its data terms, and a row in
`PROCESSOR_REGISTER.md` for each. **Not verified against a real LiveKit server:** token claims,
the webhook signature check, and the Egress request body follow LiveKit's public documentation and
are tested only with fakes. Make one test call with two accounts before turning the switch on.
Recording consent copy shown to users is legal text: counsel to approve.
