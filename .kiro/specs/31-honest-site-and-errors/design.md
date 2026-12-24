# Design: Honest site and errors

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Add `GET /api/v1/public/status` from the existing health checks, cached 30 seconds. Incidents come from a staff-written record, or the block is hidden.
- One guard in the workspace layouts, using the existing session state and `role-home.ts`. Keep the return address internal only (no open redirect).
- One error map next to the API client. Keep the request id behind "details".
- A new test `scripts/no-fixed-state.test.mjs` fails if `statusServices` or a literal `clientRisk` returns.
