# Design: Become a freelancer programme

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- App `programme`: `Step`, `StepVersion`, `StepProgress` with evidence (type, object id). Reuse `freelancer_launchpad.state` for detection and `freelancer_mentor` for human review.
- Practice uses the Dalel message unit. Rehearsal text is never shown to real clients.
- Starter projects are normal requests with `starter=true`, so contracts, funding and disputes stay the same.
- Leave a link slot for the USAM education platform. No shared login is assumed.
