# Uppy (task 10) and LiveKit (task 11): plan only

Neither package can be installed in this wave (no new npm packages). The code that does not need
them is built; the rest is described here.

## Uppy

Built: the backend side. `POST /files/uploads` returns the shape of Uppy's `@uppy/aws-s3` plugin
with `shouldUseMultipart`: part size, numbered presigned URLs; `complete` takes `[{number, etag}]`.
The frontend `src/services/files.ts` (built) uploads with `fetch`/`XMLHttpRequest`, with a progress callback and
the same three calls, in the message composer.

To do when npm packages are allowed: add `@uppy/core`, `@uppy/dashboard`, `@uppy/aws-s3`; write a
small adapter that maps `createMultipartUpload`, `signPart` and `completeMultipartUpload` to the
three API calls (the server has no `listParts` or `abort` yet: add `DELETE /files/uploads/<id>`);
put the Dashboard inline in deliverables, portfolio and messages; keep the i18n strings in
`phrases.ts`.

## LiveKit

Not built. A join token is a JWT signed with the LiveKit API secret, which needs only PyJWT
(already installed), but the room model, consent flow, recording egress and billing metering
belong to Spec 11 and need a LiveKit server (or LiveKit Cloud account), keys and a processor
register row. Without those, an endpoint would issue tokens for a server that does not exist.

Plan: `apps/realtime` gets `CallRoom(conversation|project, livekit_room, created_by)` and
`POST /calls/rooms`, `POST /calls/rooms/<id>/token` (members only, 10-minute token, identity =
user uuid). Recording only after both parties send `consent` events; egress to S3; webhook (HMAC
checked) to a transcription engine, then `meeting.recap` (Spec 05). Duration metering feeds the
per-minute billing in Spec 11. Frontend: `livekit-client` and `@livekit/components-react`, a call
button in the conversation header opening a sheet.
