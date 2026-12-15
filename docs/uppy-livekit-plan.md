# Uppy (task 10) and LiveKit (task 11): what is built, what needs npm

## Uppy

Built (server): `POST /files/uploads` returns presigned multipart parts, plus the three calls Uppy's
`@uppy/aws-s3` plugin needs when it asks for one part at a time: `POST /files/uploads/<id>/parts/sign`,
`GET /files/uploads/<id>/parts` and `POST /files/uploads/<id>/abort` (see `docs/files.md`).

Built (client, no package): `src/services/uppy-s3-adapter.ts` has the five functions the plugin
takes (`createMultipartUpload`, `signPart`, `listParts`, `abortMultipartUpload`,
`completeMultipartUpload`) written against that API and tested with `scripts/uppy-adapter.test.mjs`.
`src/services/files.ts` (fetch and XHR, no package) is what the message composer and the
deliverable form (`milestones-tab.tsx`) use today.

**Needs npm** (not installed in this wave): `@uppy/core`, `@uppy/dashboard`, `@uppy/aws-s3`. Then:
`uppy.use(AwsS3, { shouldUseMultipart: true, ...makeUppyS3Adapter(apiRequest) })`, put the
Dashboard in the deliverable form, the portfolio editor and the composer, and keep every visible
string in `phrases.ts`. The adapter refuses the local backend (no parts there), so keep `files.ts`
as the fallback when `FILES_BACKEND=local`.

## LiveKit (server side built, off by default)

Built: `apps/realtime/calls.py`, `call_views.py`, `models.py` (`CallRoom`, `CallConsent`), see
`docs/calls.md` for the API, settings, flow and what was not verified against a real LiveKit
project. Tokens are JWTs signed with PyJWT, so no LiveKit package is needed on the server.

**Needs npm**: `livekit-client` and `@livekit/components-react` for the call button in the
conversation header, the sheet with `<VideoConference>`, the consent prompt and the recap card.
The client calls `POST /calls/rooms`, `POST /calls/rooms/<id>/token`, `POST .../consent`,
`POST .../recording/start` and `POST .../end`, and reads the recap from `GET /calls/rooms/<id>` or
the project workspace (`calls`).
