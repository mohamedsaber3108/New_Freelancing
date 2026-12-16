# Uppy (task 10) and LiveKit (task 11): what is built on the client

## Uppy

Built: `src/components/files/uppy-uploader.tsx` opens the Uppy Dashboard (`@uppy/core`,
`@uppy/dashboard`, `@uppy/locales`, English and Arabic, RTL aware). It is used in three places:

| Place | Scope | File |
|---|---|---|
| Milestone submit form (deliverables) | `deliverable`, `contextId` = project id | `src/features/workspace/milestones-tab.tsx` |
| Message composer | `message`, `contextId` = conversation id | `src/features/platform/messaging.tsx` |
| New portfolio piece | `portfolio` | `src/routes/freelancer.portfolio.tsx` |

The bytes go through `uploadFile` in `src/services/files.ts`, which already speaks the apps/files API
for both backends: S3 multipart with presigned parts (3 parts at a time), or the local PUT, then
`/complete`. Limits per scope (`src/lib/uppy-config.ts`) match the server policy; the server stays the
authority. The Uppy code loads when the picker mounts, not with the page.

Spec vs code: Uppy 6's `@uppy/aws-s3` no longer takes `createMultipartUpload`/`signPart` callbacks
(it signs requests itself, with `signRequest` or Companion). `src/services/uppy-s3-adapter.ts` was
written for the older callback API, so the plugin is not installed and the adapter is unused by the
app (its test still runs). Delete both once nobody wants the plugin route.

Not done: the portfolio form only keeps the uploaded file names in the page; there is no endpoint
that attaches a portfolio file to a portfolio item yet (needs a server change). Resume after a closed
tab (Golden Retriever) is not enabled.

## LiveKit (flag off)

Built: `src/features/calls/call-panel.tsx` in the conversation header. It renders nothing unless the
build sets `VITE_CALLS_ENABLED=true`, and the server answers 404 unless `CALLS_ENABLED` is on too.
Flow: `POST /calls/rooms` `{conversationId}`, `POST .../consent` `{recording}`, `POST .../token`,
then `livekit-client` connects (loaded only on join), publishes microphone and camera, shows remote
tracks, and Leave disconnects and calls `POST .../end`. Mute and camera toggles are included.

Not done: the recap card and a consent prompt for members already in the room (the checkbox only
covers the person starting or joining); no `@livekit/components-react`. Recording consent copy is
legal text: counsel to approve. Nothing was run against a real LiveKit server.
